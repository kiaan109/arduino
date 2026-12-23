"""Makes Rivals.html: the whole game in one file, lettering included, so it opens in a browser with no internet and no app.
Usage: one-file.py GAME_FOLDER OUT   (GAME_FOLDER is the app/game folder made by build.sh: index.html and fonts/)"""
import base64, os, re, sys
src, out = sys.argv[1:3]
page = open(os.path.join(src, 'index.html'), encoding='utf-8').read()
data = lambda p: 'data:font/woff2;base64,' + base64.b64encode(open(os.path.join(src, p), 'rb').read()).decode()
def sheet(m):
    path = m.group(1); css = open(os.path.join(src, path), encoding='utf-8').read()
    return '<style>' + re.sub(r'url\(["\']?([^"\')]+\.woff2)["\']?\)', lambda u: 'url(' + data(os.path.normpath(os.path.join(os.path.dirname(path), u.group(1)))) + ')', css) + '</style>'
page = re.sub(r'<link rel="stylesheet" href="([^":]+\.css)">', sheet, page)
page = re.sub(r'url\(["\']?((?:\./)?fonts/[^"\')]+\.woff2)["\']?\)', lambda u: 'url(' + data(u.group(1)) + ')', page)
head = page[:page.index('<body')]
assert 'data:font/woff2' in head and 'fonts/' not in head.replace('data:font/', '') and 'googleapis' not in head, 'the lettering is not inside the file'
open(out, 'w', encoding='utf-8').write(page)
print(out, len(page) // 1024, 'KB')
