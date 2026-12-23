// Only used by GitHub's Mac: plays the game inside the app with real mouse and key events and prints what happened.
#define TEST 1
#import "Rivals/Rivals/main.m"
static void spin(double s) { NSDate *end = [NSDate dateWithTimeIntervalSinceNow:s]; while (end.timeIntervalSinceNow > 0) { NSEvent *e = [NSApp nextEventMatchingMask:NSEventMaskAny untilDate:[NSDate dateWithTimeIntervalSinceNow:0.02] inMode:NSDefaultRunLoopMode dequeue:YES]; if (e) [NSApp sendEvent:e]; } }
static WKWebView *W;
static NSString *js(NSString *s) { __block NSString *out = nil; [W callAsyncJavaScript:[NSString stringWithFormat:@"return (%@)", s] arguments:nil inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:^(id r, NSError *e) { out = e ? [NSString stringWithFormat:@"ERR %@", e.userInfo[@"WKJavaScriptExceptionMessage"] ?: e.localizedDescription] : [NSString stringWithFormat:@"%@", r]; }]; for (int i = 0; i < 400 && !out; i++) spin(0.02); return out ?: @"no answer"; }
static void say(NSString *s) { printf("RESULT %s\n", s.UTF8String); fflush(stdout); }
void runTest(App *a) {
    W = a.web; NSWindow *w = a.window; BOOL open = NO; for (int i = 0; i < 100 && !open; i++) { open = [js(@"window.blockshot && blockshot.state === 'hub' ? 1 : 0") isEqual:@"1"]; spin(0.2); }
    say([NSString stringWithFormat:@"open %d | copy inside %d | %@ | webgl2 %@ | webrtc %@ | friends button %@", open, a.inside, js(@"location.href"), js(@"!!document.createElement('canvas').getContext('webgl2')"), js(@"!!window.RTCPeerConnection"), js(@"!!document.querySelector('[data-hub=friends]')")]);
    say([NSString stringWithFormat:@"coins kept from last time %@", js(@"blockshot.S.coins")]); js(@"(()=>{const s=JSON.parse(localStorage.getItem('blockshot')||'{}');s.coins=(s.coins||0)+5;s.seen=1;localStorage.setItem('blockshot',JSON.stringify(s));return 1})()");
    js(@"(blockshot.S.w0='sniper',blockshot.startRange(),1)"); spin(1.5); NSPoint c = NSMakePoint(NSMidX(W.bounds), NSMidY(W.bounds));
    for (int t = 0; t < 2; t++) { [w sendEvent:[NSEvent mouseEventWithType:t ? NSEventTypeLeftMouseUp : NSEventTypeLeftMouseDown location:c modifierFlags:0 timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil eventNumber:1 clickCount:1 pressure:1]]; spin(0.1); } spin(1);
    say([NSString stringWithFormat:@"window active %d | page focus %@ | lock asked %d | mouse locked %@ | state %@", w.isKeyWindow, js(@"document.hasFocus()"), a.locks, js(@"!!document.pointerLockElement"), js(@"blockshot.state")]);
    NSString *aim = @""; for (int t = 0; t < 2; t++) { [w sendEvent:[NSEvent keyEventWithType:t ? NSEventTypeKeyUp : NSEventTypeKeyDown location:NSZeroPoint modifierFlags:0 timestamp:NSProcessInfo.processInfo.systemUptime windowNumber:w.windowNumber context:nil characters:@"e" charactersIgnoringModifiers:@"e" isARepeat:NO keyCode:14]]; spin(0.5); aim = [aim stringByAppendingFormat:@" %@", js(@"!!blockshot.keys.aim")]; } say([@"hold E, let go:" stringByAppendingString:aim]);
    NSString *y = js(@"blockshot.P.yaw"); for (int i = 0; i < 10; i++) { CGEventRef e = CGEventCreateMouseEvent(NULL, kCGEventMouseMoved, CGPointMake(NSMidX(w.frame) + i, NSMaxY(NSScreen.mainScreen.frame) - NSMidY(w.frame)), kCGMouseButtonLeft); CGEventSetIntegerValueField(e, kCGMouseEventDeltaX, 12); CGEventPost(kCGHIDEventTap, e); CFRelease(e); spin(0.03); } spin(0.4);
    say([NSString stringWithFormat:@"mouse look %@ to %@ | sound %@", y, js(@"blockshot.P.yaw"), js(@"blockshot.AC ? blockshot.AC.state : 'none'")]); exit(0);
}
