#!/bin/bash
# Builds Rivals.app (Apple chip and Intel in one) and Rivals-Mac.zip. Runs on a Mac. Usage: build.sh OUT_FOLDER [TEST]
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"; out="$1"; mode="${2:-}"; app="$out/Rivals.app"; mkdir -p "$out"; rm -rf "$app"; mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
src=("$here/main.swift"); flags=(-O); if [ "$mode" = TEST ]; then src+=("$here/test.swift"); flags+=(-D TEST); fi
for a in arm64 x86_64; do swiftc "${flags[@]}" -swift-version 5 -target $a-apple-macos12.3 "${src[@]}" -o "$out/rivals-$a"; done
lipo -create "$out/rivals-arm64" "$out/rivals-x86_64" -output "$app/Contents/MacOS/Rivals"; rm "$out/rivals-arm64" "$out/rivals-x86_64"
cp "$here/../index.html" "$app/Contents/Resources/game.html"
set="$out/icon.iconset"; mkdir -p "$set"; for s in 16 32 128 256 512; do sips -z $s $s "$here/../icon.png" --out "$set/icon_${s}x$s.png" >/dev/null; sips -z $((s*2)) $((s*2)) "$here/../icon.png" --out "$set/icon_${s}x$s@2x.png" >/dev/null; done
iconutil -c icns "$set" -o "$app/Contents/Resources/icon.icns"; rm -r "$set"
cat > "$app/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>Rivals</string><key>CFBundleDisplayName</key><string>Rivals</string>
<key>CFBundleIdentifier</key><string>io.github.rivals-on-your-browser.mac</string><key>CFBundleExecutable</key><string>Rivals</string>
<key>CFBundlePackageType</key><string>APPL</string><key>CFBundleIconFile</key><string>icon</string>
<key>CFBundleShortVersionString</key><string>2.0</string><key>CFBundleVersion</key><string>20</string>
<key>LSMinimumSystemVersion</key><string>12.3</string><key>LSApplicationCategoryType</key><string>public.app-category.action-games</string>
<key>NSHighResolutionCapable</key><true/><key>NSPrincipalClass</key><string>NSApplication</string>
</dict></plist>
P
plutil -lint "$app/Contents/Info.plist"; codesign --force -s - "$app"; codesign --verify --strict --deep "$app"
ditto -c -k --keepParent "$app" "$out/Rivals-Mac.zip"
