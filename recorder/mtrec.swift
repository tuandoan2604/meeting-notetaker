// mtrec — ghi âm hệ thống (âm thanh cuộc họp) + micro trên macOS 15+ bằng ScreenCaptureKit.
// Không cần cài driver ảo (BlackHole). Lần đầu chạy macOS sẽ hỏi quyền "Ghi màn hình & âm thanh hệ thống" và "Micro".
//
// Dùng: mtrec <thư-mục-ra>            -> tạo system.m4a, mic.m4a, meta.json (thêm screen.mp4 nếu có --screen)
//       Dừng bằng Ctrl+C / SIGTERM / gõ "q" + Enter.
import AVFoundation
import CoreMedia
import Foundation
import ScreenCaptureKit

setvbuf(stdout, nil, _IOLBF, 0)

func log(_ s: String) {
    FileHandle.standardError.write((s + "\n").data(using: .utf8)!)
}

final class TrackWriter {
    let url: URL
    private var writer: AVAssetWriter?
    private var input: AVAssetWriterInput?
    private(set) var firstPTS: CMTime?
    private(set) var hostStart: Double?
    private(set) var samples = 0

    init(url: URL) { self.url = url }

    func append(_ sb: CMSampleBuffer) {
        guard CMSampleBufferDataIsReady(sb), CMSampleBufferGetNumSamples(sb) > 0 else { return }
        if writer == nil {
            do {
                try? FileManager.default.removeItem(at: url)
                let w = try AVAssetWriter(outputURL: url, fileType: .m4a)
                var settings: [String: Any] = [
                    AVFormatIDKey: kAudioFormatMPEG4AAC,
                    AVNumberOfChannelsKey: 1,
                    AVEncoderBitRateKey: 96000,
                ]
                if let fmt = CMSampleBufferGetFormatDescription(sb),
                   let asbd = CMAudioFormatDescriptionGetStreamBasicDescription(fmt)?.pointee {
                    settings[AVSampleRateKey] = asbd.mSampleRate
                } else {
                    settings[AVSampleRateKey] = 48000
                }
                let inp = AVAssetWriterInput(mediaType: .audio, outputSettings: settings)
                inp.expectsMediaDataInRealTime = true
                w.add(inp)
                w.startWriting()
                let pts = CMSampleBufferGetPresentationTimeStamp(sb)
                w.startSession(atSourceTime: pts)
                writer = w
                input = inp
                firstPTS = pts
                hostStart = Date().timeIntervalSince1970
                log("[mtrec] bắt đầu ghi \(url.lastPathComponent)")
            } catch {
                log("[mtrec] lỗi tạo file \(url.lastPathComponent): \(error)")
                return
            }
        }
        if let inp = input, inp.isReadyForMoreMediaData {
            if inp.append(sb) { samples += 1 }
        }
    }

    func finish(_ group: DispatchGroup) {
        guard let w = writer, let inp = input else { return }
        group.enter()
        inp.markAsFinished()
        w.finishWriting {
            if w.status == .failed { log("[mtrec] lỗi ghi \(self.url.lastPathComponent): \(String(describing: w.error))") }
            group.leave()
        }
    }
}

/// Quay màn hình 1 khung/giây (screen.mp4) để lấy slide. Lặp lại khung cũ khi màn hình không đổi,
/// vì ScreenCaptureKit chỉ gửi khung mới khi có thay đổi mà ffmpeg cần mốc thời gian liên tục.
final class ScreenWriter {
    private let writer: AVAssetWriter
    private let input: AVAssetWriterInput
    private let adaptor: AVAssetWriterInputPixelBufferAdaptor
    private var latest: CVPixelBuffer?
    private var started = false

    init?(url: URL, width: Int, height: Int) {
        guard let w = try? AVAssetWriter(outputURL: url, fileType: .mp4) else { return nil }
        writer = w
        input = AVAssetWriterInput(mediaType: .video, outputSettings: [
            AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: width, AVVideoHeightKey: height,
            AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 400_000, AVVideoMaxKeyFrameIntervalKey: 60],
        ])
        input.expectsMediaDataInRealTime = true
        adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: nil)
        writer.add(input)
    }

    func update(_ sb: CMSampleBuffer) {
        if let pb = CMSampleBufferGetImageBuffer(sb) { latest = pb }
    }

    func tick() {
        guard let pb = latest else { return }
        let now = CMClockGetTime(CMClockGetHostTimeClock())
        if !started {
            guard writer.startWriting() else { return }
            writer.startSession(atSourceTime: now)
            started = true
        }
        if input.isReadyForMoreMediaData { adaptor.append(pb, withPresentationTime: now) }
    }

    func finish(_ group: DispatchGroup) {
        guard started else { return }
        group.enter()
        input.markAsFinished()
        writer.finishWriting {
            if self.writer.status == .failed { log("[mtrec] lỗi ghi màn hình: \(String(describing: self.writer.error))") }
            group.leave()
        }
    }
}

/// Ghi thêm PCM 16 kHz mono Int16 (thô) để chép lời trực tiếp (AssemblyAI Streaming) trong lúc họp.
final class PcmTap {
    private let handle: FileHandle
    private var converter: AVAudioConverter?
    private var inFormat: AVAudioFormat?
    private let outFormat = AVAudioFormat(commonFormat: .pcmFormatInt16, sampleRate: 16000, channels: 1, interleaved: true)!

    init?(url: URL) {
        FileManager.default.createFile(atPath: url.path, contents: nil)
        guard let h = try? FileHandle(forWritingTo: url) else { return nil }
        handle = h
    }

    func append(_ sb: CMSampleBuffer, gain: Float = 1.0) {
        guard let fd = CMSampleBufferGetFormatDescription(sb),
              let asbdPtr = CMAudioFormatDescriptionGetStreamBasicDescription(fd) else { return }
        let frames = AVAudioFrameCount(CMSampleBufferGetNumSamples(sb))
        guard frames > 0 else { return }
        if inFormat == nil {
            var asbd = asbdPtr.pointee
            inFormat = AVAudioFormat(streamDescription: &asbd)
            if let f = inFormat { converter = AVAudioConverter(from: f, to: outFormat) }
        }
        guard let inF = inFormat, let conv = converter,
              let inBuf = AVAudioPCMBuffer(pcmFormat: inF, frameCapacity: frames) else { return }
        inBuf.frameLength = frames
        guard CMSampleBufferCopyPCMDataIntoAudioBufferList(sb, at: 0, frameCount: Int32(frames),
                                                          into: inBuf.mutableAudioBufferList) == noErr else { return }
        let cap = AVAudioFrameCount(Double(frames) * 16000 / inF.sampleRate) + 64
        guard let outBuf = AVAudioPCMBuffer(pcmFormat: outFormat, frameCapacity: cap) else { return }
        var fed = false
        var err: NSError?
        conv.convert(to: outBuf, error: &err) { _, status in
            if fed { status.pointee = .noDataNow; return nil }
            fed = true
            status.pointee = .haveData
            return inBuf
        }
        guard err == nil, outBuf.frameLength > 0, let p = outBuf.int16ChannelData?[0] else { return }
        let count = Int(outBuf.frameLength)
        if gain <= 0.001 {
            memset(p, 0, count * 2)
        } else if gain < 0.999 {
            for i in 0..<count { p[i] = Int16(clamping: Int(Float(p[i]) * gain)) }
        }
        handle.write(Data(bytes: p, count: count * 2))
    }

    func close() { try? handle.close() }
}

final class Recorder: NSObject, SCStreamOutput, SCStreamDelegate {
    let outDir: URL
    let system: TrackWriter
    let mic: TrackWriter
    var stream: SCStream?
    let queue = DispatchQueue(label: "mtrec.audio")
    var stopping = false
    let startedAt = Date()
    var sysTap: PcmTap?
    var micTap: PcmTap?
    var screen: ScreenWriter?
    var screenTimer: DispatchSourceTimer?

    init(outDir: URL, live: Bool) {
        self.outDir = outDir
        system = TrackWriter(url: outDir.appendingPathComponent("system.m4a"))
        mic = TrackWriter(url: outDir.appendingPathComponent("mic.m4a"))
        if live {
            sysTap = PcmTap(url: outDir.appendingPathComponent("system.live.pcm"))
            micTap = PcmTap(url: outDir.appendingPathComponent("mic.live.pcm"))
        }
    }

    func start(withMic: Bool, withSystem: Bool, withScreen: Bool) async throws {
        useEchoGate = withMic && withSystem
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: true)
        guard let display = content.displays.first else { throw NSError(domain: "mtrec", code: 1, userInfo: [NSLocalizedDescriptionKey: "Không tìm thấy màn hình"]) }
        let filter = SCContentFilter(display: display, excludingApplications: [], exceptingWindows: [])
        let cfg = SCStreamConfiguration()
        cfg.capturesAudio = withSystem
        cfg.excludesCurrentProcessAudio = true
        cfg.sampleRate = 48000
        cfg.channelCount = 1
        cfg.width = 2
        cfg.height = 2
        cfg.minimumFrameInterval = CMTime(value: 1, timescale: 2)
        cfg.queueDepth = 3
        if withScreen {
            cfg.width = 1920
            cfg.height = 1920 * display.height / display.width / 2 * 2
            cfg.pixelFormat = kCVPixelFormatType_420YpCbCr8BiPlanarVideoRange
            cfg.minimumFrameInterval = CMTime(value: 1, timescale: 1)
            cfg.queueDepth = 5  // ScreenWriter giữ lại 1 khung
            screen = ScreenWriter(url: outDir.appendingPathComponent("screen.mp4"), width: cfg.width, height: cfg.height)
        }
        if withMic {
            if #available(macOS 15.0, *) {
                cfg.captureMicrophone = true
                if let dev = AVCaptureDevice.default(for: .audio) {
                    cfg.microphoneCaptureDeviceID = dev.uniqueID
                    log("[mtrec] micro: \(dev.localizedName)")
                }
            }
        }
        let s = SCStream(filter: filter, configuration: cfg, delegate: self)
        try s.addStreamOutput(self, type: .screen, sampleHandlerQueue: queue)
        if withSystem {
            try s.addStreamOutput(self, type: .audio, sampleHandlerQueue: queue)
        }
        if withMic, #available(macOS 15.0, *) {
            try s.addStreamOutput(self, type: .microphone, sampleHandlerQueue: queue)
        }
        try await s.startCapture()
        stream = s
        print("RECORDING \(outDir.path)")
        // In mức âm lượng 20 lần/giây để thanh đo trên giao diện chuyển động mượt
        let t = DispatchSource.makeTimerSource(queue: queue)
        t.schedule(deadline: .now() + 0.05, repeating: 0.05)
        t.setEventHandler { [weak self] in
            guard let self = self, !self.stopping else { return }
            print(String(format: "LEVEL sys=%.3f mic=%.3f", self.sysLevel, self.micLevel))
            self.sysLevel *= 0.6
            self.micLevel *= 0.6
        }
        t.resume()
        levelTimer = t
        if let sc = screen {
            let st = DispatchSource.makeTimerSource(queue: queue)
            st.schedule(deadline: .now(), repeating: 1)
            st.setEventHandler { [weak self] in if self?.stopping == false { sc.tick() } }
            st.resume()
            screenTimer = st
        }
    }

    var sysLevel: Double = 0
    var micLevel: Double = 0
    var sysRmsEnv: Double = 0
    var sysHoldUntil: CFAbsoluteTime = 0
    var useEchoGate = false
    var levelTimer: DispatchSourceTimer?

    /// RMS tuyến tính (0..1) của 1 sample buffer
    func rms(_ sb: CMSampleBuffer) -> Double {
        guard let fmt = CMSampleBufferGetFormatDescription(sb),
              let asbd = CMAudioFormatDescriptionGetStreamBasicDescription(fmt)?.pointee,
              let block = CMSampleBufferGetDataBuffer(sb) else { return 0 }
        var length = 0
        var ptr: UnsafeMutablePointer<Int8>?
        guard CMBlockBufferGetDataPointer(block, atOffset: 0, lengthAtOffsetOut: nil, totalLengthOut: &length, dataPointerOut: &ptr) == noErr,
              let p = ptr, length > 0 else { return 0 }
        var sum = 0.0
        var n = 0
        if asbd.mFormatFlags & kAudioFormatFlagIsFloat != 0 && asbd.mBitsPerChannel == 32 {
            p.withMemoryRebound(to: Float32.self, capacity: length / 4) { f in
                let count = length / 4
                var i = 0
                while i < count { let v = Double(f[i]); sum += v * v; n += 1; i += 4 }
            }
        } else if asbd.mBitsPerChannel == 16 {
            p.withMemoryRebound(to: Int16.self, capacity: length / 2) { s in
                let count = length / 2
                var i = 0
                while i < count { let v = Double(s[i]) / 32768.0; sum += v * v; n += 1; i += 4 }
            }
        }
        guard n > 0 else { return 0 }
        return sqrt(sum / Double(n))
    }

    func levelFromRms(_ r: Double) -> Double {
        let db = 20 * log10(max(r, 1e-6))
        return min(1, max(0, (db + 60) / 60))
    }

    func stream(_ stream: SCStream, didOutputSampleBuffer sb: CMSampleBuffer, of type: SCStreamOutputType) {
        if stopping { return }
        switch type {
        case .audio:
            system.append(sb)
            sysTap?.append(sb)
            let r = rms(sb)
            sysRmsEnv = max(r, sysRmsEnv * 0.85)
            if r > 0.008 { sysHoldUntil = CFAbsoluteTimeGetCurrent() + 0.28 }
            sysLevel = max(sysLevel, levelFromRms(r))
        case .screen: screen?.update(sb)
        default:
            if #available(macOS 15.0, *), type == .microphone {
                mic.append(sb)  // luôn giữ bản ghi gốc mic.m4a
                let r = rms(sb)
                let now = CFAbsoluteTimeGetCurrent()
                // Chống vọng loa vào micro khi họp online: khi loa đang phát mà mức mic không vượt trội hơn loa,
                // tắt tiếng kênh streaming mic để không chép trùng lời người khác thành giọng chủ máy.
                let sysActive = useEchoGate && (sysRmsEnv > 0.008 || now < sysHoldUntil)
                let isBleed = sysActive && (r < max(sysRmsEnv * 1.15, 0.035))
                micTap?.append(sb, gain: isBleed ? 0.0 : 1.0)
                if !isBleed { micLevel = max(micLevel, levelFromRms(r)) }
            }
        }
    }

    func stream(_ stream: SCStream, didStopWithError error: Error) {
        log("[mtrec] stream dừng do lỗi: \(error)")
        stop()
    }

    func stop() {
        queue.async {
            if self.stopping { return }
            self.stopping = true
            let finishAll = {
                let g = DispatchGroup()
                self.system.finish(g)
                self.mic.finish(g)
                self.screen?.finish(g)
                self.sysTap?.close()
                self.micTap?.close()
                g.notify(queue: .main) {
                    self.writeMeta()
                    print("STOPPED")
                    exit(0)
                }
            }
            if let s = self.stream {
                s.stopCapture { _ in self.queue.async { finishAll() } }
            } else {
                finishAll()
            }
        }
    }

    func writeMeta() {
        var tracks: [[String: Any]] = []
        let t0 = [system.firstPTS, mic.firstPTS].compactMap { $0 }.map { CMTimeGetSeconds($0) }.min() ?? 0
        for (name, w) in [("system", system), ("mic", mic)] where w.firstPTS != nil && w.samples > 0 {
            tracks.append([
                "name": name,
                "file": w.url.lastPathComponent,
                "offset_ms": Int((CMTimeGetSeconds(w.firstPTS!) - t0) * 1000),
                "buffers": w.samples,
            ])
        }
        let meta: [String: Any] = [
            "started_at": ISO8601DateFormatter().string(from: startedAt),
            "ended_at": ISO8601DateFormatter().string(from: Date()),
            "tracks": tracks,
        ]
        if let data = try? JSONSerialization.data(withJSONObject: meta, options: .prettyPrinted) {
            try? data.write(to: outDir.appendingPathComponent("meta.json"))
        }
    }
}

// ---------------------------------------------------------------- main
let args = CommandLine.arguments
guard args.count >= 2 else {
    log("Dùng: mtrec <thư-mục-ra> [--no-mic] [--no-system] [--live] [--screen]")
    exit(2)
}
let outDir = URL(fileURLWithPath: args[1], isDirectory: true)
try? FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
let withMic = !args.contains("--no-mic")
let withSystem = !args.contains("--no-system")
let rec = Recorder(outDir: outDir, live: args.contains("--live"))

signal(SIGINT, SIG_IGN)
signal(SIGTERM, SIG_IGN)
let sigint = DispatchSource.makeSignalSource(signal: SIGINT, queue: .main)
let sigterm = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
sigint.setEventHandler { rec.stop() }
sigterm.setEventHandler { rec.stop() }
sigint.resume()
sigterm.resume()

DispatchQueue.global().async {
    while let line = readLine() {
        if line.trimmingCharacters(in: .whitespaces).lowercased() == "q" { rec.stop(); break }
    }
}

Task {
    do {
        try await rec.start(withMic: withMic, withSystem: withSystem, withScreen: args.contains("--screen"))
    } catch {
        log("[mtrec] không bắt đầu được: \(error.localizedDescription)")
        log("[mtrec] Kiểm tra: System Settings > Privacy & Security > Screen & System Audio Recording (và Microphone) đã bật cho Terminal/ứng dụng chạy lệnh này chưa.")
        print("ERROR \(error.localizedDescription)")
        exit(1)
    }
}

dispatchMain()
