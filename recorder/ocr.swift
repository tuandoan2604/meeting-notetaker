// ocr — đọc chữ trong ảnh bằng Apple Vision (offline, miễn phí).
// Dùng: ocr <ảnh1> [ảnh2 ...]       -> mỗi ảnh in 1 dòng JSON {"file":..., "text":..., "lines":[...]}
//       ocr --langs                  -> liệt kê ngôn ngữ hỗ trợ
//       ocr --render <thư-mục> <tệp...>  -> tách trang PDF / chuyển ảnh (kể cả HEIC) thành p_0001.jpg..., in đường dẫn
import Foundation
import Vision
import AppKit
import ImageIO
import UniformTypeIdentifiers

setvbuf(stdout, nil, _IOLBF, 0)

func request() -> VNRecognizeTextRequest {
    let r = VNRecognizeTextRequest()
    r.recognitionLevel = .accurate
    r.usesLanguageCorrection = true
    let want = ["vi-VT", "vi-VN", "en-US"]
    if let supported = try? r.supportedRecognitionLanguages() {
        let langs = want.filter { supported.contains($0) }
        if !langs.isEmpty { r.recognitionLanguages = langs }
    }
    if #available(macOS 13.0, *) { r.automaticallyDetectsLanguage = false }
    return r
}

let args = Array(CommandLine.arguments.dropFirst())
if args.first == "--langs" {
    print((try? request().supportedRecognitionLanguages())?.joined(separator: ",") ?? "")
    exit(0)
}

func fail(_ s: String) -> Never {
    FileHandle.standardError.write((s + "\n").data(using: .utf8)!)
    exit(1)
}

let maxPages = 300
let maxSide: CGFloat = 1920

func pdfPage(_ page: CGPDFPage) -> CGImage? {
    let box = page.getBoxRect(.cropBox)
    let turned = page.rotationAngle % 180 != 0
    let w = turned ? box.height : box.width, h = turned ? box.width : box.height
    guard w > 0, h > 0 else { return nil }
    let k = maxSide / max(w, h)
    guard let ctx = CGContext(data: nil, width: Int(w * k), height: Int(h * k), bitsPerComponent: 8, bytesPerRow: 0,
                              space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return nil }
    ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 1))
    ctx.fill(CGRect(x: 0, y: 0, width: w * k, height: h * k))
    ctx.scaleBy(x: k, y: k)
    // getDrawingTransform chỉ thu nhỏ, không phóng to -> phóng bằng scaleBy ở trên
    ctx.concatenate(page.getDrawingTransform(.cropBox, rect: CGRect(x: 0, y: 0, width: w, height: h), rotate: 0, preserveAspectRatio: true))
    ctx.drawPDFPage(page)
    return ctx.makeImage()
}

if args.first == "--render" {
    guard args.count >= 3 else { fail("Dùng: ocr --render <thư-mục> <tệp...>") }
    let dir = URL(fileURLWithPath: args[1], isDirectory: true)
    var n = 0
    func save(_ img: CGImage?, _ name: String) {
        n += 1
        let out = dir.appendingPathComponent(String(format: "p_%04d.jpg", n))
        guard let img = img,
              let dst = CGImageDestinationCreateWithURL(out as CFURL, UTType.jpeg.identifier as CFString, 1, nil) else { fail("Không đọc được: \(name)") }
        CGImageDestinationAddImage(dst, img, [kCGImageDestinationLossyCompressionQuality: 0.85] as CFDictionary)
        guard CGImageDestinationFinalize(dst) else { fail("Không ghi được ảnh: \(out.path)") }
        print(out.path)
    }
    for f in args.dropFirst(2) {
        let url = URL(fileURLWithPath: f), name = url.lastPathComponent
        if url.pathExtension.lowercased() == "pdf" {
            guard let doc = CGPDFDocument(url as CFURL) else { fail("Không đọc được PDF: \(name)") }
            if !doc.isUnlocked { fail("PDF có mật khẩu, hãy bỏ mật khẩu rồi nhập lại: \(name)") }
            if doc.numberOfPages > maxPages { fail("PDF quá dài (\(doc.numberOfPages) trang, tối đa \(maxPages)): \(name)") }
            for i in stride(from: 1, through: doc.numberOfPages, by: 1) {
                autoreleasepool { save(doc.page(at: i).flatMap(pdfPage), "\(name) trang \(i)") }
            }
        } else {
            // Ảnh điện thoại: xoay đúng chiều theo EXIF
            let opt = [kCGImageSourceCreateThumbnailFromImageAlways: true, kCGImageSourceCreateThumbnailWithTransform: true,
                       kCGImageSourceThumbnailMaxPixelSize: Int(maxSide)] as CFDictionary
            save(CGImageSourceCreateWithURL(url as CFURL, nil).flatMap { CGImageSourceCreateThumbnailAtIndex($0, 0, opt) }, name)
        }
    }
    exit(0)
}

for path in args {
    var out: [String: Any] = ["file": path]
    guard let img = NSImage(contentsOfFile: path),
          let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
        out["error"] = "không đọc được ảnh"
        print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
        continue
    }
    let req = request()
    let handler = VNImageRequestHandler(cgImage: cg, options: [:])
    do {
        try handler.perform([req])
        let obs = (req.results ?? []).sorted {
            // trên xuống dưới, trái sang phải
            abs($0.boundingBox.midY - $1.boundingBox.midY) > 0.01 ? $0.boundingBox.midY > $1.boundingBox.midY : $0.boundingBox.minX < $1.boundingBox.minX
        }
        var lines: [[String: Any]] = []
        for o in obs {
            guard let c = o.topCandidates(1).first else { continue }
            let b = o.boundingBox
            lines.append(["t": c.string, "c": Double(c.confidence), "h": Double(b.height), "y": Double(1 - b.maxY), "x": Double(b.minX)])
        }
        out["lines"] = lines
        out["text"] = lines.compactMap { $0["t"] as? String }.joined(separator: "\n")
    } catch {
        out["error"] = error.localizedDescription
    }
    print(String(data: try! JSONSerialization.data(withJSONObject: out), encoding: .utf8)!)
}
