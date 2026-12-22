// Desktop window around the same index.html that runs in the browser. No game logic lives here.
const { app, BrowserWindow, Menu, protocol, session, shell } = require('electron');
const fs = require('fs'), path = require('path');
const HOME = 'game://rivals/index.html', dir = path.join(__dirname, 'game');
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.woff2': 'font/woff2' };
protocol.registerSchemesAsPrivileged([{ scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true } }]); // a fixed address, so skins and settings are kept
if (!app.requestSingleInstanceLock()) app.quit();
let win;
function open() {
  win = new BrowserWindow({ width: 1280, height: 800, minWidth: 640, minHeight: 420, backgroundColor: '#0a123c', title: 'Rivals on your browser', show: false, webPreferences: { backgroundThrottling: false, spellcheck: false } });
  win.once('ready-to-show', () => win.show());
  win.on('closed', () => { win = null; });
  const web = url => { if (/^https:\/\//.test(url)) shell.openExternal(url); };
  win.webContents.setWindowOpenHandler(({ url }) => { web(url); return { action: 'deny' }; });
  win.webContents.on('will-navigate', (e, url) => { if (!url.startsWith('game://rivals/')) { e.preventDefault(); web(url); } });
  win.loadURL(HOME);
}
app.whenReady().then(() => {
  protocol.handle('game', req => {
    const file = path.join(dir, path.normalize(decodeURIComponent(new URL(req.url).pathname)));
    if (!file.startsWith(dir + path.sep) || !fs.existsSync(file)) return new Response('Not found', { status: 404 });
    return new Response(fs.readFileSync(file), { headers: { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' } });
  });
  const ok = new Set(['pointerLock', 'fullscreen', 'clipboard-sanitized-write']);
  session.defaultSession.setPermissionRequestHandler((_, what, done) => done(ok.has(what)));
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    ...(process.platform === 'darwin' ? [{ role: 'appMenu' }] : []), { role: 'editMenu' },
    { label: 'View', submenu: [{ role: 'togglefullscreen' }, { role: 'reload' }] }, { role: 'windowMenu' }
  ]));
  open(); app.on('activate', () => { if (!win) open(); });
});
app.on('second-instance', () => { if (win) { if (win.isMinimized()) win.restore(); win.focus(); } });
app.on('window-all-closed', () => app.quit());
