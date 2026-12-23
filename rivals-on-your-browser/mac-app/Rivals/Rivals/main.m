// Rivals for Mac: a native window around the Mac's own web view. No Electron.
// It opens the newest version from GitHub. With no internet (or if the page is missing) it opens game.html from inside the app,
// under the same address, so coins, skins, rank and friends are the same either way.
#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>

static NSString *const kHome = @"https://rihaanshah2015-hub.github.io/rivals-on-your-browser/";

@interface GameWindow : NSWindow
@end
@implementation GameWindow
- (void)noResponderFor:(SEL)selector {} // no error beep while keys are held
@end

@interface App : NSObject <NSApplicationDelegate, WKNavigationDelegate, WKUIDelegate, WKDownloadDelegate>
@property (strong) GameWindow *window;
@property (strong) WKWebView *web;
@property BOOL inside;
@property int locks;
@end

#ifdef TEST
void runTest(App *app);
#endif

@implementation App
- (void)applicationDidFinishLaunching:(NSNotification *)note {
    WKWebViewConfiguration *conf = [[WKWebViewConfiguration alloc] init];
    conf.mediaTypesRequiringUserActionForPlayback = WKAudiovisualMediaTypeNone;
    NSRect frame = NSMakeRect(0, 0, 1280, 800);
    self.web = [[WKWebView alloc] initWithFrame:frame configuration:conf];
    self.web.navigationDelegate = self;
    self.web.UIDelegate = self;
    self.web.autoresizingMask = NSViewWidthSizable | NSViewHeightSizable;
    self.window = [[GameWindow alloc] initWithContentRect:frame styleMask:NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskMiniaturizable | NSWindowStyleMaskResizable backing:NSBackingStoreBuffered defer:NO];
    self.window.title = @"Rivals on your browser";
    self.window.releasedWhenClosed = NO;
    self.window.minSize = NSMakeSize(640, 440);
    self.window.collectionBehavior = NSWindowCollectionBehaviorFullScreenPrimary;
    self.window.contentView = self.web;
    [self.window center];
    [self makeMenu];
    [self.window makeKeyAndOrderFront:nil];
    [self.window makeFirstResponder:self.web];
    [NSApp activateIgnoringOtherApps:YES];
    [self openGame:nil];
#ifdef TEST
    [self performSelector:@selector(startTest) withObject:nil afterDelay:0.5];
#endif
}
#ifdef TEST
- (void)startTest { runTest(self); }
#endif
- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)sender { return YES; }

- (void)openGame:(id)sender {
    self.inside = NO;
    [self.web loadRequest:[NSURLRequest requestWithURL:[NSURL URLWithString:kHome] cachePolicy:NSURLRequestReloadIgnoringLocalCacheData timeoutInterval:8]];
}
- (void)openCopyInside {
    if (self.inside) return;
    NSURL *file = [[NSBundle mainBundle] URLForResource:@"game" withExtension:@"html"];
    NSData *data = file ? [NSData dataWithContentsOfURL:file] : nil;
    if (!data) return;
    self.inside = YES;
    [self.web loadData:data MIMEType:@"text/html" characterEncodingName:@"utf-8" baseURL:[NSURL URLWithString:kHome]];
}
- (void)webView:(WKWebView *)web didFailProvisionalNavigation:(WKNavigation *)nav withError:(NSError *)error {
    if (error.code != NSURLErrorCancelled && error.code != 102) [self openCopyInside]; // 102: stopped by us below
}
- (void)webViewWebContentProcessDidTerminate:(WKWebView *)web { [self openGame:nil]; }
- (void)webView:(WKWebView *)web decidePolicyForNavigationResponse:(WKNavigationResponse *)r decisionHandler:(void (^)(WKNavigationResponsePolicy))decide {
    if (r.forMainFrame && [r.response isKindOfClass:[NSHTTPURLResponse class]] && ((NSHTTPURLResponse *)r.response).statusCode >= 400) {
        decide(WKNavigationResponsePolicyCancel);
        [self openCopyInside];
        return;
    }
    decide(r.canShowMIMEType ? WKNavigationResponsePolicyAllow : WKNavigationResponsePolicyDownload);
}
- (void)webView:(WKWebView *)web decidePolicyForNavigationAction:(WKNavigationAction *)a decisionHandler:(void (^)(WKNavigationActionPolicy))decide {
    if (a.shouldPerformDownload) { decide(WKNavigationActionPolicyDownload); return; }
    NSURL *url = a.request.URL;
    BOOL main = !a.targetFrame || a.targetFrame.mainFrame;
    if (main && [url.scheme isEqualToString:@"https"] && ![url.host isEqualToString:[NSURL URLWithString:kHome].host]) { // other sites open in the browser
        [[NSWorkspace sharedWorkspace] openURL:url];
        decide(WKNavigationActionPolicyCancel);
        return;
    }
    decide(WKNavigationActionPolicyAllow);
}
- (void)webView:(WKWebView *)web navigationAction:(WKNavigationAction *)a didBecomeDownload:(WKDownload *)d { d.delegate = self; }
- (void)webView:(WKWebView *)web navigationResponse:(WKNavigationResponse *)r didBecomeDownload:(WKDownload *)d { d.delegate = self; }
- (void)download:(WKDownload *)d decideDestinationUsingResponse:(NSURLResponse *)r suggestedFilename:(NSString *)name completionHandler:(void (^)(NSURL *))done {
    NSSavePanel *panel = [NSSavePanel savePanel];
    panel.nameFieldStringValue = name;
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse ok) {
        if (ok != NSModalResponseOK) { done(nil); return; }
        [[NSFileManager defaultManager] removeItemAtURL:panel.URL error:nil]; // the panel already asked about replacing
        done(panel.URL);
    }];
}

// Mouse look: the web view only locks the mouse if the app says yes, through these two calls.
- (void)_webViewDidRequestPointerLock:(WKWebView *)web completionHandler:(void (^)(BOOL))done { self.locks++; done(YES); }
- (void)_webViewDidLosePointerLock:(WKWebView *)web {}

- (NSMenu *)menu:(NSString *)title {
    NSMenuItem *item = [[NSMenuItem alloc] init];
    item.submenu = [[NSMenu alloc] initWithTitle:title];
    [NSApp.mainMenu addItem:item];
    return item.submenu;
}
- (void)makeMenu {
    NSApp.mainMenu = [[NSMenu alloc] init];
    NSMenu *m = [self menu:@"Rivals"];
    [m addItemWithTitle:@"About Rivals" action:@selector(orderFrontStandardAboutPanel:) keyEquivalent:@""];
    [m addItemWithTitle:@"Hide Rivals" action:@selector(hide:) keyEquivalent:@"h"];
    [m addItemWithTitle:@"Quit Rivals" action:@selector(terminate:) keyEquivalent:@"q"];
    m = [self menu:@"Edit"]; // needed for copy and paste of friend codes
    [m addItemWithTitle:@"Cut" action:@selector(cut:) keyEquivalent:@"x"];
    [m addItemWithTitle:@"Copy" action:@selector(copy:) keyEquivalent:@"c"];
    [m addItemWithTitle:@"Paste" action:@selector(paste:) keyEquivalent:@"v"];
    [m addItemWithTitle:@"Select All" action:@selector(selectAll:) keyEquivalent:@"a"];
    m = [self menu:@"View"];
    [m addItemWithTitle:@"Get newest version" action:@selector(openGame:) keyEquivalent:@"r"];
    [m addItemWithTitle:@"Full Screen" action:@selector(toggleFullScreen:) keyEquivalent:@"f"].keyEquivalentModifierMask = NSEventModifierFlagCommand | NSEventModifierFlagControl;
}
@end

int main(void) {
    @autoreleasepool {
        NSApplication *app = [NSApplication sharedApplication];
        static App *delegate;
        delegate = [[App alloc] init];
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        app.delegate = delegate;
        [app run];
    }
    return 0;
}
