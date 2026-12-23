// Only in the test build: plays the game inside the app with real mouse and key events and prints what happened.
import Cocoa
import WebKit
func runTest(_ a: App) {
    let w = a.web!; setvbuf(stdout, nil, _IONBF, 0)
    func js(_ s: String) async -> String { do { return "\(try await w.callAsyncJavaScript("return (\(s))", contentWorld: .page) ?? "nil")" } catch { return "ERR \(error)" } }
    func wait(_ s: Double) async { try? await Task.sleep(nanoseconds: UInt64(s * 1e9)) }
    func until(_ s: String, _ t: Double) async -> Bool { for _ in 0..<Int(t * 4) { if await js(s + " ? 1 : 0") == "1" { return true }; await wait(0.25) }; return false }
    func mouse(_ t: NSEvent.EventType, _ n: Int = 0) { let c = NSPoint(x: w.bounds.midX, y: w.bounds.midY)
        a.window.sendEvent(NSEvent.mouseEvent(with: t, location: c, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: a.window.windowNumber, context: nil, eventNumber: n, clickCount: 1, pressure: 1)!) }
    func key(_ t: NSEvent.EventType, _ c: String, _ k: UInt16) { a.window.sendEvent(NSEvent.keyEvent(with: t, location: .zero, modifierFlags: [], timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: a.window.windowNumber, context: nil, characters: c, charactersIgnoringModifiers: c, isARepeat: false, keyCode: k)!) }
    Task { @MainActor in
        print("RESULT game open", await until("!!window.blockshot && blockshot.state === 'hub'", 30), "| from the copy inside", a.inside, "| address", await js("location.href"))
        print("RESULT webgl", await js("!!document.createElement('canvas').getContext('webgl2')"), "| webrtc", await js("!!window.RTCPeerConnection"), "| friends in this version", await js("!!document.querySelector('[data-hub=friends]')"))
        print("RESULT coins kept from last time", await js("blockshot.S.coins")); _ = await js("(()=>{const k='blockshot',s=JSON.parse(localStorage.getItem(k)||'{}');s.coins=(s.coins||0)+5;s.seen=1;localStorage.setItem(k,JSON.stringify(s));return 1})()")
        _ = await js("(blockshot.S.w0='sniper',blockshot.startRange(),1)"); await wait(1.5)
        mouse(.leftMouseDown, 1); await wait(0.1); mouse(.leftMouseUp, 1); await wait(1)
        print("RESULT app window active", a.window.isKeyWindow, "| page has focus", await js("document.hasFocus()"), "| lock asked", a.locks, "| mouse locked", await js("!!document.pointerLockElement"), "| state", await js("blockshot.state"))
        key(.keyDown, "e", 14); await wait(0.5); let aim = await js("!!blockshot.keys.aim"); key(.keyUp, "e", 14); await wait(0.2); print("RESULT hold E aims", aim, "| let go", await js("!!blockshot.keys.aim"))
        let y0 = await js("blockshot.P.yaw"); let p = CGPoint(x: a.window.frame.midX, y: NSScreen.main!.frame.height - a.window.frame.midY)
        for i in 0..<10 { if let e = CGEvent(mouseEventSource: nil, mouseType: .mouseMoved, mouseCursorPosition: CGPoint(x: p.x + CGFloat(i), y: p.y), mouseButton: .left) { e.setIntegerValueField(.mouseEventDeltaX, value: 12); e.post(tap: .cghidEventTap) }; await wait(0.03) }
        await wait(0.4); print("RESULT mouse look turned", y0, "to", await js("blockshot.P.yaw"))
        print("RESULT sound", await js("blockshot.AC ? blockshot.AC.state : 'none'"))
        let img = try? await w.takeSnapshot(configuration: nil); if let t = img?.tiffRepresentation, let r = NSBitmapImageRep(data: t) { try? r.representation(using: .png, properties: [:])?.write(to: URL(fileURLWithPath: ProcessInfo.processInfo.environment["SHOT"] ?? "/tmp/shot.png")) }
        exit(0)
    }
}
