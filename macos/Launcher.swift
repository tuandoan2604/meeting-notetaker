// Meeting Notetaker.app: cửa sổ ứng dụng macOS bọc giao diện web.
// Chạy máy chủ đi kèm (Contents/MacOS/notetaker-server) trên một cổng trống của 127.0.0.1,
// hiển thị giao diện trong WKWebView, tắt máy chủ khi thoát.
// Biên dịch: swiftc -O -o "Meeting Notetaker" Launcher.swift (xem scripts/build_app.sh)
import AppKit
import Darwin
import UserNotifications
import WebKit

let appName = "Meeting Notetaker"

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate,
    WKScriptMessageHandlerWithReply, WKDownloadDelegate, NSWindowDelegate, NSMenuDelegate, UNUserNotificationCenterDelegate
{
    var window: NSWindow!
    var webView: WKWebView!
    var statusItem: NSStatusItem!
    var statusHeaderItem: NSMenuItem!
    var statusOpenWinItem: NSMenuItem!
    var statusOpenBrowserItem: NSMenuItem!
    var statusRecordItem: NSMenuItem!
    var statusDataItem: NSMenuItem!
    var statusLogItem: NSMenuItem!
    var statusQuitItem: NSMenuItem!
    var statusUpdateItem: NSMenuItem!
    var statusTimer: Timer?
    var updateTimer: Timer?
    var updateVersion = ""
    var isRecording = false
    var recordingTitle = ""
    var recordingElapsed = 0
    var sleepActivity: NSObjectProtocol?
    var uiLang: String = (Locale.preferredLanguages.first?.hasPrefix("vi") == true) ? "vi" : "en"
    var server: Process?
    var port: UInt16 = 0
    var ready = false
    var quitting = false
    var logURL: URL!

    func L(_ vi: String, _ en: String) -> String { uiLang == "en" ? en : vi }

    // ------------------------------------------------------------ khởi động

    func applicationDidFinishLaunching(_ note: Notification) {
        buildMenu()
        buildStatusItem()
        buildWindow()
        startServer()
    }

    func buildWindow() {
        let cfg = WKWebViewConfiguration()
        cfg.websiteDataStore = .default()
        cfg.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "notetaker")
        cfg.preferences.isElementFullscreenEnabled = true
        webView = WKWebView(frame: .zero, configuration: cfg)
        webView.navigationDelegate = self
        webView.uiDelegate = self
        webView.allowsBackForwardNavigationGestures = false
        webView.setValue(false, forKey: "drawsBackground")  // không nháy trắng khi dùng giao diện tối

        window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1280, height: 820),
                          styleMask: [.titled, .closable, .miniaturizable, .resizable],
                          backing: .buffered, defer: false)
        window.title = appName
        window.minSize = NSSize(width: 720, height: 480)
        window.contentView = webView
        window.delegate = self
        window.isReleasedWhenClosed = false
        window.center()
        window.setFrameAutosaveName("MainWindow")  // nhớ vị trí, kích thước cửa sổ
        window.makeKeyAndOrderFront(nil)
        webView.loadHTMLString(splashHTML("Đang khởi động…"), baseURL: nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    func splashHTML(_ msg: String) -> String {
        """
        <html><head><meta charset="utf-8"><style>
        :root { color-scheme: light dark; }
        body { margin:0; height:100vh; display:flex; align-items:center; justify-content:center;
               font: 14px -apple-system, sans-serif; color: #888; background: transparent; }
        .s { width:18px; height:18px; border:2px solid #8884; border-top-color:#888; border-radius:50%;
             animation: r 0.8s linear infinite; margin-right:10px; }
        @keyframes r { to { transform: rotate(360deg); } }
        </style></head><body><div class="s"></div>\(msg)</body></html>
        """
    }

    func freePort() -> UInt16 {
        let fd = socket(AF_INET, SOCK_STREAM, 0)
        guard fd >= 0 else { return 18765 }
        defer { close(fd) }
        var addr = sockaddr_in()
        addr.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
        addr.sin_family = sa_family_t(AF_INET)
        addr.sin_addr.s_addr = inet_addr("127.0.0.1")
        addr.sin_port = 0
        var len = socklen_t(MemoryLayout<sockaddr_in>.size)
        let ok = withUnsafeMutablePointer(to: &addr) { p in
            p.withMemoryRebound(to: sockaddr.self, capacity: 1) {
                Darwin.bind(fd, $0, len) == 0 && getsockname(fd, $0, &len) == 0
            }
        }
        return ok ? UInt16(bigEndian: addr.sin_port) : 18765
    }

    func startServer() {
        let macos = Bundle.main.bundleURL.appendingPathComponent("Contents/MacOS")
        let exe = macos.appendingPathComponent("notetaker-server")
        let logs = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Logs/\(appName)")
        try? FileManager.default.createDirectory(at: logs, withIntermediateDirectories: true)
        logURL = logs.appendingPathComponent("server.log")
        FileManager.default.createFile(atPath: logURL.path, contents: nil)
        let log = try? FileHandle(forWritingTo: logURL)

        port = freePort()
        let p = Process()
        p.executableURL = exe
        p.arguments = ["serve", "--port", String(port), "--host", "127.0.0.1"]
        var env = ProcessInfo.processInfo.environment
        env["NOTETAKER_BUNDLED"] = "1"
        env["NOTETAKER_VERSION"] = Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? ""
        env["NOTETAKER_BIN_DIR"] = macos.path
        env["NOTETAKER_PARENT_PID"] = String(getpid())
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["LANG"] = env["LANG"] ?? "en_US.UTF-8"
        env["PATH"] = macos.path + ":/usr/bin:/bin:/usr/sbin:/sbin"
        p.environment = env
        p.currentDirectoryURL = FileManager.default.homeDirectoryForCurrentUser
        p.standardInput = FileHandle.nullDevice
        p.standardOutput = log
        p.standardError = log
        p.terminationHandler = { [weak self] proc in
            DispatchQueue.main.async { self?.serverExited(proc.terminationStatus) }
        }
        do {
            try p.run()
            server = p
        } catch {
            fail("Không chạy được máy chủ của ứng dụng: \(error.localizedDescription)")
            return
        }
        waitReady(deadline: Date().addingTimeInterval(90))
    }

    func waitReady(deadline: Date) {
        guard !ready, !quitting, server?.isRunning == true else { return }
        let url = URL(string: "http://127.0.0.1:\(port)/api/status")!
        var req = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 2)
        req.httpMethod = "GET"
        URLSession.shared.dataTask(with: req) { [weak self] _, resp, _ in
            DispatchQueue.main.async {
                guard let self else { return }
                if (resp as? HTTPURLResponse)?.statusCode == 200 {
                    self.ready = true
                    self.updateStatusItemUI()
                    self.startStatusPolling()
                    self.startUpdatePolling()
                    self.webView.load(URLRequest(url: URL(string: "http://127.0.0.1:\(self.port)/")!))
                } else if Date() > deadline {
                    self.fail("Máy chủ của ứng dụng không phản hồi sau 90 giây.")
                } else {
                    DispatchQueue.main.asyncAfter(deadline: .now() + 0.3) { self.waitReady(deadline: deadline) }
                }
            }
        }.resume()
    }

    func serverExited(_ status: Int32) {
        server = nil
        if quitting { return }
        fail(ready ? "Máy chủ của ứng dụng đã dừng đột ngột (mã \(status))."
                   : "Không khởi động được máy chủ của ứng dụng (mã \(status)).")
    }

    func fail(_ msg: String) {
        webView.loadHTMLString(splashHTML("Có lỗi xảy ra."), baseURL: nil)
        var tail = ""
        if let s = try? String(contentsOf: logURL, encoding: .utf8) {
            tail = s.split(separator: "\n").suffix(6).joined(separator: "\n")
        }
        let a = NSAlert()
        a.alertStyle = .critical
        a.messageText = msg
        a.informativeText = (tail.isEmpty ? "" : tail + "\n\n") + "Nhật ký: \(logURL.path)"
        a.addButton(withTitle: "Thoát")
        a.addButton(withTitle: "Mở nhật ký")
        a.addButton(withTitle: "Thử lại")
        switch a.runModal() {
        case .alertSecondButtonReturn:
            NSWorkspace.shared.open(logURL)
            NSApp.terminate(nil)
        case .alertThirdButtonReturn:
            stopServer()
            ready = false
            webView.loadHTMLString(splashHTML("Đang khởi động…"), baseURL: nil)
            startServer()
        default:
            NSApp.terminate(nil)
        }
    }

    // ------------------------------------------------------------ thoát

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        guard ready, !quitting, recordingActive() else { return .terminateNow }
        let a = NSAlert()
        a.messageText = "Đang ghi cuộc họp"
        a.informativeText = "Thoát lúc này sẽ dừng ghi mà không tạo ghi chú. Hãy bấm “Dừng ghi” trong ứng dụng trước khi thoát."
        a.addButton(withTitle: "Ở lại")
        a.addButton(withTitle: "Vẫn thoát")
        return a.runModal() == .alertSecondButtonReturn ? .terminateNow : .terminateCancel
    }

    func recordingActive() -> Bool {
        let url = URL(string: "http://127.0.0.1:\(port)/api/status")!
        guard let data = try? Data(contentsOf: url),
              let js = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let rec = js["recorder"] as? [String: Any] else { return false }
        return rec["active"] as? Bool ?? false
    }

    func applicationWillTerminate(_ note: Notification) {
        quitting = true
        statusTimer?.invalidate()
        statusTimer = nil
        updateTimer?.invalidate()
        updateTimer = nil
        updateSleepAssertion(keepAwake: false)
        stopServer()
    }

    func updateSleepAssertion(keepAwake: Bool) {
        if keepAwake && sleepActivity == nil {
            sleepActivity = ProcessInfo.processInfo.beginActivity(
                options: [.idleSystemSleepDisabled, .suddenTerminationDisabled],
                reason: "Meeting Notetaker is recording or processing media"
            )
        } else if !keepAwake, let act = sleepActivity {
            ProcessInfo.processInfo.endActivity(act)
            sleepActivity = nil
        }
    }

    func stopServer() {
        guard let p = server, p.isRunning else { return }
        p.terminate()  // SIGTERM: uvicorn tắt gọn
        let until = Date().addingTimeInterval(4)
        while p.isRunning && Date() < until { usleep(50_000) }
        if p.isRunning { kill(p.processIdentifier, SIGKILL) }
        server = nil
    }

    // Đóng cửa sổ: ứng dụng vẫn chạy (đang ghi, đang xử lý tiếp), bấm biểu tượng trên Dock để mở lại
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        if !flag { window.makeKeyAndOrderFront(nil) }
        return true
    }

    // ------------------------------------------------------------ menu

    func buildMenu() {
        let main = NSMenu()
        func sub(_ title: String, _ items: [NSMenuItem]) -> NSMenu {
            let item = NSMenuItem()
            let m = NSMenu(title: title)
            items.forEach { m.addItem($0) }
            item.submenu = m
            main.addItem(item)
            return m
        }
        func it(_ t: String, _ a: Selector?, _ k: String, _ mods: NSEvent.ModifierFlags = .command) -> NSMenuItem {
            let i = NSMenuItem(title: t, action: a, keyEquivalent: k)
            i.keyEquivalentModifierMask = mods
            return i
        }
        _ = sub(appName, [
            it("Giới thiệu \(appName)", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), ""),
            it("Kiểm tra bản cập nhật…", #selector(checkForUpdates), ""),
            .separator(),
            it("Ẩn \(appName)", #selector(NSApplication.hide(_:)), "h"),
            it("Ẩn ứng dụng khác", #selector(NSApplication.hideOtherApplications(_:)), "h", [.command, .option]),
            it("Hiện tất cả", #selector(NSApplication.unhideAllApplications(_:)), ""),
            .separator(),
            it("Thoát \(appName)", #selector(NSApplication.terminate(_:)), "q"),
        ])
        _ = sub("Sửa", [
            it("Hoàn tác", Selector(("undo:")), "z"),
            it("Làm lại", Selector(("redo:")), "z", [.command, .shift]),
            .separator(),
            it("Cắt", #selector(NSText.cut(_:)), "x"),
            it("Sao chép", #selector(NSText.copy(_:)), "c"),
            it("Dán", #selector(NSText.paste(_:)), "v"),
            it("Chọn tất cả", #selector(NSText.selectAll(_:)), "a"),
        ])
        _ = sub("Xem", [
            it("Tải lại", #selector(reload), "r"),
            it("Mở trên trình duyệt web", #selector(openInBrowser), "o", [.command, .shift]),
            .separator(),
            it("Phóng to chữ", #selector(zoomIn), "+"),
            it("Thu nhỏ chữ", #selector(zoomOut), "-"),
            it("Cỡ chữ mặc định", #selector(zoomReset), "0"),
            .separator(),
            it("Toàn màn hình", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control]),
        ])
        let win = sub("Cửa sổ", [
            it("Thu nhỏ", #selector(NSWindow.performMiniaturize(_:)), "m"),
            it("Phóng to", #selector(NSWindow.performZoom(_:)), ""),
            it("Đóng", #selector(NSWindow.performClose(_:)), "w"),
            .separator(),
            it("Mở thư mục dữ liệu", #selector(openDataFolder), ""),
            it("Mở nhật ký", #selector(openLog), ""),
        ])
        NSApp.windowsMenu = win
        NSApp.mainMenu = main
    }

    @objc func checkForUpdates() {
        guard ready else { return }
        window.makeKeyAndOrderFront(nil)
        webView.evaluateJavaScript("window.checkUpdateNow && window.checkUpdateNow()", completionHandler: nil)
    }

    @objc func showUpdate() {
        guard ready else { return }
        showMainWindow()
        webView.evaluateJavaScript("window.showUpdateDialog && window.showUpdateDialog()", completionHandler: nil)
    }

    func startUpdatePolling() {
        UNUserNotificationCenter.current().delegate = self
        updateTimer?.invalidate()
        // The server caches the manifest for 6 h, so this hourly poll reaches the network at most every 6 h.
        updateTimer = Timer.scheduledTimer(withTimeInterval: 3600, repeats: true) { [weak self] _ in self?.pollUpdateOnce() }
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) { [weak self] in self?.pollUpdateOnce() }
    }

    func pollUpdateOnce() {
        guard ready, !quitting, port > 0 else { return }
        let url = URL(string: "http://127.0.0.1:\(port)/api/update")!
        let req = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 15)
        URLSession.shared.dataTask(with: req) { [weak self] data, _, _ in
            guard let data, let js = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return }
            let announce = (js["available"] as? Bool ?? false) && !(js["skipped"] as? Bool ?? false)
            let latest = announce ? (js["latest"] as? String ?? "") : ""
            let notes = js["notes"]
            DispatchQueue.main.async {
                guard let self else { return }
                if latest != self.updateVersion {
                    self.updateVersion = latest
                    self.updateStatusItemUI()
                }
                guard !latest.isEmpty else { return }
                var text = notes as? String ?? ""
                if let byLang = notes as? [String: Any] {
                    text = (byLang[self.uiLang] ?? byLang["vi"] ?? byLang["en"]) as? String ?? ""
                }
                self.notifyUpdate(version: latest, notes: text)
            }
        }.resume()
    }

    /// One system notification per release; the permission prompt appears only when there is something to announce.
    func notifyUpdate(version: String, notes: String) {
        let key = "notifiedUpdateVersion"
        guard UserDefaults.standard.string(forKey: key) != version else { return }
        let content = UNMutableNotificationContent()
        content.title = L("Đã có \(appName) \(version)", "\(appName) \(version) is available")
        let firstLine = notes.split(whereSeparator: \.isNewline).first.map(String.init) ?? ""
        content.body = firstLine.isEmpty ? L("Bấm để xem chi tiết và tải về.", "Click to view details and download.") : firstLine
        content.sound = .default
        let center = UNUserNotificationCenter.current()
        center.requestAuthorization(options: [.alert, .sound]) { granted, _ in
            guard granted else { return }
            center.add(UNNotificationRequest(identifier: "update-\(version)", content: content, trigger: nil)) { err in
                if err == nil { UserDefaults.standard.set(version, forKey: key) }
            }
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void)
    {
        // Only called while the app is in front, where the in-app dialog already announces the release.
        DispatchQueue.main.async { completionHandler(self.window.isVisible ? [] : [.banner, .sound]) }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void)
    {
        DispatchQueue.main.async {
            self.showUpdate()
            completionHandler()
        }
    }

    @objc func reload() {
        if ready { webView.reload() }
    }
    @objc func zoomIn() { webView.pageZoom = min(webView.pageZoom + 0.1, 2.0) }
    @objc func zoomOut() { webView.pageZoom = max(webView.pageZoom - 0.1, 0.6) }
    @objc func zoomReset() { webView.pageZoom = 1.0 }
    @objc func openDataFolder() {
        let p = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent("Library/Application Support/\(appName)")
        NSWorkspace.shared.open(p)
    }
    @objc func openLog() { NSWorkspace.shared.open(logURL) }

    // ------------------------------------------------------------ biểu tượng thanh menu (menu bar)

    func buildStatusItem() {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let btn = statusItem.button {
            btn.toolTip = appName
            btn.imagePosition = .imageLeading
        }
        let menu = NSMenu()
        menu.delegate = self

        statusHeaderItem = NSMenuItem(title: "Đang khởi động…", action: nil, keyEquivalent: "")
        statusHeaderItem.isEnabled = false
        menu.addItem(statusHeaderItem)
        statusUpdateItem = NSMenuItem(title: "", action: #selector(showUpdate), keyEquivalent: "")
        statusUpdateItem.target = self
        statusUpdateItem.isHidden = true
        menu.addItem(statusUpdateItem)
        menu.addItem(.separator())

        let openWin = NSMenuItem(title: L("Mở cửa sổ \(appName)", "Open \(appName)"), action: #selector(showMainWindow), keyEquivalent: "")
        openWin.target = self
        statusOpenWinItem = openWin
        menu.addItem(openWin)

        statusOpenBrowserItem = NSMenuItem(title: L("Mở trên trình duyệt web", "Open in Web Browser"), action: #selector(openInBrowser), keyEquivalent: "")
        statusOpenBrowserItem.target = self
        menu.addItem(statusOpenBrowserItem)

        statusRecordItem = NSMenuItem(title: L("Ghi cuộc họp mới", "New Recording"), action: #selector(openRecordView), keyEquivalent: "")
        statusRecordItem.target = self
        menu.addItem(statusRecordItem)

        menu.addItem(.separator())

        let dataItem = NSMenuItem(title: L("Mở thư mục dữ liệu", "Open Data Folder"), action: #selector(openDataFolder), keyEquivalent: "")
        dataItem.target = self
        statusDataItem = dataItem
        menu.addItem(dataItem)

        let logItem = NSMenuItem(title: L("Mở nhật ký", "Open Log"), action: #selector(openLog), keyEquivalent: "")
        logItem.target = self
        statusLogItem = logItem
        menu.addItem(logItem)

        menu.addItem(.separator())

        let quitItem = NSMenuItem(title: L("Thoát \(appName)", "Quit \(appName)"), action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        statusQuitItem = quitItem
        menu.addItem(quitItem)

        statusItem.menu = menu
        updateStatusItemUI()
    }

    func menuWillOpen(_ menu: NSMenu) {
        pollStatusOnce()
        updateStatusItemUI()
    }

    func startStatusPolling() {
        statusTimer?.invalidate()
        statusTimer = Timer.scheduledTimer(withTimeInterval: 2.0, repeats: true) { [weak self] _ in
            self?.pollStatusOnce()
        }
    }

    func pollStatusOnce() {
        guard ready, !quitting, port > 0 else { return }
        let url = URL(string: "http://127.0.0.1:\(port)/api/status")!
        var req = URLRequest(url: url, cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 1.5)
        req.httpMethod = "GET"
        URLSession.shared.dataTask(with: req) { [weak self] data, _, _ in
            guard let data,
                  let js = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
                  let rec = js["recorder"] as? [String: Any] else { return }
            let active = rec["active"] as? Bool ?? false
            let title = rec["title"] as? String ?? ""
            let elapsed = rec["elapsed"] as? Int ?? 0
            let lang = js["ui_lang"] as? String
            let counts = js["counts"] as? [String: Int] ?? [:]
            let busyQueue = counts.contains { $0.key != "done" && $0.key != "error" && $0.value > 0 }
            DispatchQueue.main.async {
                guard let self else { return }
                self.updateSleepAssertion(keepAwake: active || busyQueue)
                let langChanged = (lang == "vi" || lang == "en") && lang != self.uiLang
                if let lang, lang == "vi" || lang == "en" { self.uiLang = lang }
                let changed = langChanged || (self.isRecording != active) || (self.recordingElapsed != elapsed) || (self.recordingTitle != title)
                self.isRecording = active
                self.recordingTitle = title
                self.recordingElapsed = elapsed
                if changed { self.updateStatusItemUI() }
            }
        }.resume()
    }

    func formatElapsed(_ secs: Int) -> String {
        let h = secs / 3600
        let m = (secs % 3600) / 60
        let s = secs % 60
        return h > 0 ? String(format: "%d:%02d:%02d", h, m, s) : String(format: "%02d:%02d", m, s)
    }

    func loadMenuBarIcon(recording: Bool) -> NSImage? {
        let name = recording ? "MenuBarIconRec" : "MenuBarIcon"
        if let img = Bundle.main.image(forResource: NSImage.Name(name)) {
            img.size = NSSize(width: 18, height: 18)
            img.isTemplate = !recording
            return img
        }
        // Dự phòng nếu thiếu tệp tài nguyên
        if recording {
            let cfg = NSImage.SymbolConfiguration(pointSize: 13, weight: .semibold)
                .applying(.init(paletteColors: [.systemRed]))
            let img = NSImage(systemSymbolName: "record.circle.fill", accessibilityDescription: "Đang ghi")?
                .withSymbolConfiguration(cfg)
            img?.isTemplate = false
            return img
        }
        let cfg = NSImage.SymbolConfiguration(pointSize: 13, weight: .medium)
        let img = NSImage(systemSymbolName: "waveform", accessibilityDescription: appName)?
            .withSymbolConfiguration(cfg)
        img?.isTemplate = true
        return img
    }

    func updateStatusItemUI() {
        guard let btn = statusItem?.button else { return }
        statusOpenWinItem?.title = L("Mở cửa sổ \(appName)", "Open \(appName)")
        statusOpenBrowserItem?.title = L("Mở trên trình duyệt web", "Open in Web Browser")
        statusDataItem?.title = L("Mở thư mục dữ liệu", "Open Data Folder")
        statusLogItem?.title = L("Mở nhật ký", "Open Log")
        statusQuitItem?.title = L("Thoát \(appName)", "Quit \(appName)")
        statusUpdateItem?.title = L("Đã có bản \(updateVersion)…", "Version \(updateVersion) Available…")
        statusUpdateItem?.isHidden = updateVersion.isEmpty
        if isRecording {
            btn.image = loadMenuBarIcon(recording: true)
            let t = formatElapsed(recordingElapsed)
            btn.title = " " + t
            btn.toolTip = L("\(appName) — Đang ghi (\(t))", "\(appName) — Recording (\(t))")
            let label = recordingTitle.isEmpty ? L("Đang ghi", "Recording") : L("Đang ghi: \(recordingTitle)", "Recording: \(recordingTitle)")
            statusHeaderItem?.title = "● \(label) (\(t))"
            statusRecordItem?.title = L("Xem phiên đang ghi", "View Active Recording")
        } else {
            btn.image = loadMenuBarIcon(recording: false)
            btn.title = ""
            btn.toolTip = appName
            statusHeaderItem?.title = ready
                ? L("Đang chạy · 127.0.0.1:\(port)", "Running · 127.0.0.1:\(port)")
                : L("Đang khởi động…", "Starting…")
            statusRecordItem?.title = L("Ghi cuộc họp mới", "New Recording")
        }
        statusOpenBrowserItem?.isEnabled = ready
        statusRecordItem?.isEnabled = ready
    }

    @objc func showMainWindow() {
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    @objc func openInBrowser() {
        guard ready, port > 0, let url = URL(string: "http://127.0.0.1:\(port)/") else { return }
        NSWorkspace.shared.open(url)
    }

    @objc func openRecordView() {
        showMainWindow()
        guard ready, port > 0, let url = URL(string: "http://127.0.0.1:\(port)/#/record") else { return }
        webView.load(URLRequest(url: url))
    }

    // ------------------------------------------------------------ điều hướng: liên kết ngoài mở bằng trình duyệt

    func isLocal(_ url: URL?) -> Bool {
        guard let url else { return false }
        if url.scheme == "about" || url.scheme == "data" || url.scheme == "blob" { return true }
        return (url.host == "127.0.0.1" || url.host == "localhost") && url.port == Int(port)
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void)
    {
        let url = action.request.url
        if isLocal(url) || action.targetFrame?.isMainFrame == false && url?.scheme != "file" {
            decisionHandler(action.shouldPerformDownload ? .download : .allow)
            return
        }
        if let url, ["http", "https", "mailto"].contains(url.scheme ?? "") { NSWorkspace.shared.open(url) }
        decisionHandler(.cancel)  // kể cả file:// khi thả tệp ra ngoài vùng kéo thả
    }

    func webView(_ webView: WKWebView, decidePolicyFor resp: WKNavigationResponse,
                 decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void)
    {
        let attach = ((resp.response as? HTTPURLResponse)?.value(forHTTPHeaderField: "Content-Disposition") ?? "")
            .lowercased().hasPrefix("attachment")
        decisionHandler(attach || !resp.canShowMIMEType ? .download : .allow)
    }

    func webView(_ webView: WKWebView, navigationAction: WKNavigationAction, didBecome download: WKDownload) {
        download.delegate = self
    }

    func webView(_ webView: WKWebView, navigationResponse: WKNavigationResponse, didBecome download: WKDownload) {
        download.delegate = self
    }

    func download(_ download: WKDownload, decideDestinationUsing response: URLResponse, suggestedFilename: String,
                  completionHandler: @escaping (URL?) -> Void)
    {
        let dir = FileManager.default.urls(for: .downloadsDirectory, in: .userDomainMask)[0]
        var dest = dir.appendingPathComponent(suggestedFilename)
        let base = dest.deletingPathExtension().lastPathComponent, ext = dest.pathExtension
        var n = 1
        while FileManager.default.fileExists(atPath: dest.path) {
            n += 1
            dest = dir.appendingPathComponent("\(base) (\(n))" + (ext.isEmpty ? "" : ".\(ext)"))
        }
        completionHandler(dest)
    }

    func downloadDidFinish(_ download: WKDownload) {
        if let u = download.progress.fileURL { NSWorkspace.shared.activateFileViewerSelecting([u]) }
    }

    func webViewWebContentProcessDidTerminate(_ webView: WKWebView) {
        if ready { webView.reload() }
    }

    // ------------------------------------------------------------ WKUIDelegate: cửa sổ mới, chọn tệp, hộp thoại JS

    func webView(_ webView: WKWebView, createWebViewWith configuration: WKWebViewConfiguration,
                 for action: WKNavigationAction, windowFeatures: WKWindowFeatures) -> WKWebView?
    {
        // target=_blank / window.open: mở bằng trình duyệt mặc định (YouTube, Drive, tệp xuất)
        if let url = action.request.url { NSWorkspace.shared.open(url) }
        return nil
    }

    func webView(_ webView: WKWebView, runOpenPanelWith parameters: WKOpenPanelParameters,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping ([URL]?) -> Void)
    {
        let p = NSOpenPanel()
        p.allowsMultipleSelection = parameters.allowsMultipleSelection
        p.canChooseDirectories = parameters.allowsDirectories
        p.canChooseFiles = true
        p.beginSheetModal(for: window) { r in completionHandler(r == .OK ? p.urls : nil) }
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void)
    {
        let a = NSAlert()
        a.messageText = message
        a.addButton(withTitle: "OK")
        a.beginSheetModal(for: window) { _ in completionHandler() }
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void)
    {
        let a = NSAlert()
        a.messageText = message
        a.addButton(withTitle: "OK")
        a.addButton(withTitle: "Hủy")
        a.beginSheetModal(for: window) { r in completionHandler(r == .alertFirstButtonReturn) }
    }

    func webView(_ webView: WKWebView, runJavaScriptTextInputPanelWithPrompt prompt: String, defaultText: String?,
                 initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (String?) -> Void)
    {
        let a = NSAlert()
        a.messageText = prompt
        let f = NSTextField(frame: NSRect(x: 0, y: 0, width: 320, height: 24))
        f.stringValue = defaultText ?? ""
        a.accessoryView = f
        a.addButton(withTitle: "OK")
        a.addButton(withTitle: "Hủy")
        a.window.initialFirstResponder = f
        a.beginSheetModal(for: window) { r in completionHandler(r == .alertFirstButtonReturn ? f.stringValue : nil) }
    }

    // ------------------------------------------------------------ cầu nối JS: window.webkit.messageHandlers.notetaker

    func userContentController(_ ucc: WKUserContentController, didReceive message: WKScriptMessage,
                               replyHandler: @escaping (Any?, String?) -> Void)
    {
        guard isLocal(message.frameInfo.request.url),
              let body = message.body as? [String: Any], let action = body["action"] as? String
        else { return replyHandler(nil, "Yêu cầu không hợp lệ") }
        switch action {
        case "pickFolder":
            let p = NSOpenPanel()
            p.canChooseDirectories = true
            p.canChooseFiles = false
            p.message = "Chọn thư mục chứa video hoặc âm thanh"
            p.prompt = "Chọn"
            p.beginSheetModal(for: window) { r in replyHandler(r == .OK ? (p.url?.path ?? "") : "", nil) }
        case "refreshUpdate":
            pollUpdateOnce()
            replyHandler(true, nil)
        default:
            replyHandler(nil, "Không hỗ trợ: \(action)")
        }
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.setActivationPolicy(.regular)
app.run()
