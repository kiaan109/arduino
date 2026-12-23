// Rivals for Mac: a small native window around the Mac's own web view. No Electron.
// It opens the newest version from GitHub. With no internet (or if the page is missing) it opens the copy inside the app,
// under the same address, so coins, skins, rank and friends are the same either way.
import Cocoa
import WebKit

let home = URL(string: "https://rihaanshah2015-hub.github.io/rivals-on-your-browser/")!

final class GameWindow: NSWindow { override func noResponder(for eventSelector: Selector) {} } // no error beep while keys are held

final class App: NSObject, NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate {
    var window: GameWindow!, web: WKWebView!, inside = false, locks = 0

    func applicationDidFinishLaunching(_ n: Notification) {
        let conf = WKWebViewConfiguration()
        conf.mediaTypesRequiringUserActionForPlayback = []
        conf.preferences.isElementFullscreenEnabled = true
        web = WKWebView(frame: NSRect(x: 0, y: 0, width: 1280, height: 800), configuration: conf)
        web.navigationDelegate = self; web.uiDelegate = self; web.autoresizingMask = [.width, .height]
        window = GameWindow(contentRect: web.frame, styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        window.title = "Rivals on your browser"; window.isReleasedWhenClosed = false; window.minSize = NSSize(width: 640, height: 440)
        window.backgroundColor = NSColor(red: 0.08, green: 0.07, blue: 0.11, alpha: 1)
        window.collectionBehavior = [.fullScreenPrimary]; window.contentView = web; window.center(); window.setFrameAutosaveName("game")
        makeMenu(); window.makeKeyAndOrderFront(nil); window.makeFirstResponder(web); NSApp.activate(ignoringOtherApps: true)
        load()
        #if TEST
        runTest(self)
        #endif
    }
    func applicationShouldTerminateAfterLastWindowClosed(_ s: NSApplication) -> Bool { true }

    @objc func load() { inside = false; web.load(URLRequest(url: home, cachePolicy: .reloadRevalidatingCacheData, timeoutInterval: 8)) }
    func loadInside() {
        guard !inside, let f = Bundle.main.url(forResource: "game", withExtension: "html"), let d = try? Data(contentsOf: f) else { return }
        inside = true; web.load(d, mimeType: "text/html", characterEncodingName: "utf-8", baseURL: home)
    }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        let c = (e as NSError).code; if c != NSURLErrorCancelled && c != 102 { loadInside() } // 102: stopped by us below
    }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { load() }
    func webView(_ w: WKWebView, decidePolicyFor r: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        if r.isForMainFrame, let h = r.response as? HTTPURLResponse, h.statusCode >= 400 { decisionHandler(.cancel); loadInside(); return }
        decisionHandler(r.canShowMIMEType ? .allow : .download)
    }
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        if a.shouldPerformDownload { decisionHandler(.download); return }
        if let u = a.request.url, a.targetFrame?.isMainFrame ?? true, u.scheme == "https", u.host != home.host { NSWorkspace.shared.open(u); decisionHandler(.cancel); return } // other sites open in the browser
        decisionHandler(.allow)
    }
    func webView(_ w: WKWebView, navigationAction: WKNavigationAction, didBecome d: WKDownload) { d.delegate = self }
    func webView(_ w: WKWebView, navigationResponse: WKNavigationResponse, didBecome d: WKDownload) { d.delegate = self }
    func download(_ d: WKDownload, decideDestinationUsing r: URLResponse, suggestedFilename name: String, completionHandler: @escaping (URL?) -> Void) {
        let p = NSSavePanel(); p.nameFieldStringValue = name; p.beginSheetModal(for: window) { ok in
            if ok == .OK, let u = p.url { try? FileManager.default.removeItem(at: u); completionHandler(u) } else { completionHandler(nil) } }
    }

    // Mouse look: the web view only locks the mouse if the app says yes, through these two calls.
    @objc(_webViewDidRequestPointerLock:completionHandler:) func lockMouse(_ w: WKWebView, done: @escaping (Bool) -> Void) { locks += 1; done(true) }
    @objc(_webViewDidLosePointerLock:) func lostMouse(_ w: WKWebView) {}

    func makeMenu() {
        let bar = NSMenu()
        func menu(_ t: String, _ items: [(String, Selector?, String, NSEvent.ModifierFlags)]) {
            let m = NSMenu(title: t), i = NSMenuItem(); i.submenu = m; bar.addItem(i)
            for (n, s, k, f) in items { if n == "-" { m.addItem(.separator()); continue }; let q = NSMenuItem(title: n, action: s, keyEquivalent: k); q.keyEquivalentModifierMask = f; m.addItem(q) }
        }
        menu("Rivals", [("About Rivals", #selector(NSApplication.orderFrontStandardAboutPanel(_:)), "", []), ("-", nil, "", []), ("Hide Rivals", #selector(NSApplication.hide(_:)), "h", .command), ("Quit Rivals", #selector(NSApplication.terminate(_:)), "q", .command)])
        menu("Edit", [("Cut", #selector(NSText.cut(_:)), "x", .command), ("Copy", #selector(NSText.copy(_:)), "c", .command), ("Paste", #selector(NSText.paste(_:)), "v", .command), ("Select All", #selector(NSText.selectAll(_:)), "a", .command)])
        menu("View", [("Get newest version", #selector(load), "r", .command), ("Full Screen", #selector(NSWindow.toggleFullScreen(_:)), "f", [.command, .control])])
        NSApp.mainMenu = bar
    }
}

let app = NSApplication.shared, delegate = App()
app.setActivationPolicy(.regular); app.delegate = delegate; app.run()
