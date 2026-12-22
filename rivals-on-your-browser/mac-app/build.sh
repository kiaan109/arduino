#!/bin/bash
# Builds the Mac app on Linux or a Mac. Usage: ./build.sh WORKDIR   (needs curl, unzip, zip, npm, python3 with Pillow, rcodesign)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); work=$(mkdir -p "$1" && cd "$1" && pwd); V=45.8.2; NAME="Rivals on your browser"; SIGN=${RCODESIGN:-rcodesign}
app="$work/app"; rm -rf "$app"; mkdir -p "$app/game/fonts" "$work/dl"
cp "$here/main.js" "$here/package.json" "$app/"
( cd "$work/dl"; for p in lilita-one nunito; do [ -d $p ] || { mkdir $p; tar xzf "$(npm pack @fontsource/$p --silent)" -C $p --strip-components=1; }; done )
cp "$work/dl/lilita-one/files/lilita-one-latin-400-normal.woff2" "$app/game/fonts/lilita.woff2"
for w in 700 900; do cp "$work/dl/nunito/files/nunito-latin-$w-normal.woff2" "$app/game/fonts/nunito$w.woff2"; done
cat > "$app/game/fonts/fonts.css" <<'CSS'
@font-face{font-family:'Lilita One';src:url(lilita.woff2) format('woff2');font-weight:400}
@font-face{font-family:Nunito;src:url(nunito700.woff2) format('woff2');font-weight:700}
@font-face{font-family:Nunito;src:url(nunito900.woff2) format('woff2');font-weight:900}
CSS
python3 - "$here/../index.html" "$app/game/index.html" <<'PY'
import re,sys
s=open(sys.argv[1],encoding='utf8').read(); s,n=re.subn(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>','<link rel="stylesheet" href="fonts/fonts.css">',s); assert n==1
open(sys.argv[2],'w',encoding='utf8').write(s)
PY
python3 "$here/icon.py" "$work/icon.icns"
for arch in ${ARCHS:-arm64 x64}; do
  z="$work/dl/electron-$arch.zip"; [ -s "$z" ] || curl -fsSL -o "$z" "https://github.com/electron/electron/releases/download/v$V/electron-v$V-darwin-$arch.zip"
  out="$work/$arch"; rm -rf "$out"; mkdir -p "$out"; unzip -q "$z" "Electron.app/*" -d "$out"; B="$out/$NAME.app"; mv "$out/Electron.app" "$B"
  cp -R "$app" "$B/Contents/Resources/app"; rm -f "$B/Contents/Resources/default_app.asar"; cp "$work/icon.icns" "$B/Contents/Resources/electron.icns"
  find "$B" -name '*.lproj' -maxdepth 8 ! -name 'en.lproj' ! -name 'en_US.lproj' ! -name 'Base.lproj' -prune -exec rm -rf {} +
  python3 - "$B/Contents/Info.plist" "$NAME" <<'PY'
import plistlib,sys
p=sys.argv[1]; d=plistlib.load(open(p,'rb')); d.update(CFBundleName=sys.argv[2],CFBundleDisplayName=sys.argv[2],CFBundleIdentifier='io.github.rivals-on-your-browser',CFBundleShortVersionString='1.2.0',CFBundleVersion='3',LSApplicationCategoryType='public.app-category.games')
for k in [k for k in d if k.startswith('NS') and k.endswith('UsageDescription')]: del d[k]
d.pop('ElectronAsarIntegrity',None); plistlib.dump(d,open(p,'wb')); print('needs macOS',d['LSMinimumSystemVersion'],'or newer')
PY
  python3 - "$B" <<'PY' # Electron's helpers do not name their program, and without that they cannot be signed as apps
import glob,os,plistlib,sys
for p in glob.glob(sys.argv[1]+'/Contents/Frameworks/*.app/Contents/Info.plist'):
    d=plistlib.load(open(p,'rb')); x=os.path.basename(p[:-len('.app/Contents/Info.plist')]); assert os.path.exists(os.path.dirname(p)+'/MacOS/'+x); d['CFBundleExecutable']=x; plistlib.dump(d,open(p,'wb'))
PY
  "$SIGN" sign --entitlements-xml-file "$here/entitlements.plist" "$B" >"$work/sign-$arch.log" 2>&1 || { tail -20 "$work/sign-$arch.log"; exit 1; } # ad-hoc signature: not from a paid Apple account
  if grep -qiE "could not find|no main executable" "$work/sign-$arch.log"; then echo "signing is incomplete"; exit 1; fi; python3 "$here/check_seals.py" "$B"
  n=$([ $arch = arm64 ] && echo Apple-chip || echo Intel); rm -f "$work/Rivals-Mac-$n.zip"; ( cd "$out"; zip -qry9 "$work/Rivals-Mac-$n.zip" "$NAME.app" ); ls -lh "$work/Rivals-Mac-$n.zip"
done
