"""Writes the Xcode project file and the icon sizes, then zips the project. Usage: make.py OUT.zip"""
import json, os, sys, zipfile
from PIL import Image
here = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(here, 'Rivals'); A = P + '/Rivals/Assets.xcassets'
info = {'author': 'xcode', 'version': 1}; ico = Image.open(here + '/../icon.png').convert('RGBA'); L = []
for s in (16, 32, 128, 256, 512):
    for k in (1, 2):
        n = f'icon_{s}@{k}x.png'; ico.resize((s * k, s * k), Image.LANCZOS).save(f'{A}/AppIcon.appiconset/{n}'); L.append({'filename': n, 'idiom': 'mac', 'scale': f'{k}x', 'size': f'{s}x{s}'})
json.dump({'info': info}, open(A + '/Contents.json', 'w'), indent=2); json.dump({'images': L, 'info': info}, open(A + '/AppIcon.appiconset/Contents.json', 'w'), indent=2)
i = lambda n: f'A1B2C3D4E5F60000000000{n:02X}'
common = '''ALWAYS_SEARCH_USER_PATHS = NO; CLANG_ENABLE_MODULES = YES; CLANG_ENABLE_OBJC_ARC = YES; GCC_C_LANGUAGE_STANDARD = gnu11; MACOSX_DEPLOYMENT_TARGET = 12.3; SDKROOT = macosx;'''
target = '''ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon; CODE_SIGN_IDENTITY = "-"; CODE_SIGN_STYLE = Manual; DEVELOPMENT_TEAM = ""; CURRENT_PROJECT_VERSION = 20; MARKETING_VERSION = 2.0; GENERATE_INFOPLIST_FILE = YES; INFOPLIST_KEY_LSApplicationCategoryType = "public.app-category.action-games"; INFOPLIST_KEY_NSPrincipalClass = NSApplication; PRODUCT_BUNDLE_IDENTIFIER = "io.github.rivals-on-your-browser.mac"; PRODUCT_NAME = "$(TARGET_NAME)";'''
conf = lambda n, name, s: f'{i(n)} = {{isa = XCBuildConfiguration; buildSettings = {{{s}}}; name = {name}; }};'
lst = lambda n, a, b: f'{i(n)} = {{isa = XCConfigurationList; buildConfigurations = ({i(a)}, {i(b)}); defaultConfigurationIsVisible = 0; defaultConfigurationName = Release; }};'
phase = lambda n, kind, f: f'{i(n)} = {{isa = {kind}; buildActionMask = 2147483647; files = ({f}); runOnlyForDeploymentPostprocessing = 0; }};'
objs = [
 f'{i(1)} = {{isa = PBXBuildFile; fileRef = {i(11)}; }};', f'{i(2)} = {{isa = PBXBuildFile; fileRef = {i(12)}; }};', f'{i(3)} = {{isa = PBXBuildFile; fileRef = {i(13)}; }};', f'{i(4)} = {{isa = PBXBuildFile; fileRef = {i(14)}; }};', f'{i(5)} = {{isa = PBXBuildFile; fileRef = {i(15)}; }};',
 f'{i(11)} = {{isa = PBXFileReference; lastKnownFileType = sourcecode.c.objc; path = main.m; sourceTree = "<group>"; }};', f'{i(12)} = {{isa = PBXFileReference; lastKnownFileType = text.html; path = game.html; sourceTree = "<group>"; }};', f'{i(13)} = {{isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = Assets.xcassets; sourceTree = "<group>"; }};',
 f'{i(14)} = {{isa = PBXFileReference; lastKnownFileType = wrapper.framework; name = Cocoa.framework; path = System/Library/Frameworks/Cocoa.framework; sourceTree = SDKROOT; }};', f'{i(15)} = {{isa = PBXFileReference; lastKnownFileType = wrapper.framework; name = WebKit.framework; path = System/Library/Frameworks/WebKit.framework; sourceTree = SDKROOT; }};',
 f'{i(16)} = {{isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = Rivals.app; sourceTree = BUILT_PRODUCTS_DIR; }};',
 f'{i(20)} = {{isa = PBXGroup; children = ({i(21)}, {i(22)}, {i(23)}); sourceTree = "<group>"; }};', f'{i(21)} = {{isa = PBXGroup; children = ({i(11)}, {i(12)}, {i(13)}); path = Rivals; sourceTree = "<group>"; }};', f'{i(22)} = {{isa = PBXGroup; children = ({i(14)}, {i(15)}); name = Frameworks; sourceTree = "<group>"; }};', f'{i(23)} = {{isa = PBXGroup; children = ({i(16)}); name = Products; sourceTree = "<group>"; }};',
 phase(30, 'PBXSourcesBuildPhase', i(1)), phase(31, 'PBXFrameworksBuildPhase', i(4) + ', ' + i(5)), phase(32, 'PBXResourcesBuildPhase', i(2) + ', ' + i(3)),
 f'{i(40)} = {{isa = PBXNativeTarget; buildConfigurationList = {i(51)}; buildPhases = ({i(30)}, {i(31)}, {i(32)}); buildRules = (); dependencies = (); name = Rivals; productName = Rivals; productReference = {i(16)}; productType = "com.apple.product-type.application"; }};',
 f'{i(41)} = {{isa = PBXProject; attributes = {{LastUpgradeCheck = 1500; }}; buildConfigurationList = {i(50)}; compatibilityVersion = "Xcode 13.0"; developmentRegion = en; hasScannedForEncodings = 0; knownRegions = (en, Base); mainGroup = {i(20)}; productRefGroup = {i(23)}; projectDirPath = ""; projectRoot = ""; targets = ({i(40)}); }};',
 conf(60, 'Debug', common + ' ONLY_ACTIVE_ARCH = YES; GCC_OPTIMIZATION_LEVEL = 0;'), conf(61, 'Release', common), conf(62, 'Debug', target), conf(63, 'Release', target), lst(50, 60, 61), lst(51, 62, 63)]
open(P + '/Rivals.xcodeproj/project.pbxproj', 'w').write('// !$*UTF8*$!\n{\n\tarchiveVersion = 1;\n\tclasses = {};\n\tobjectVersion = 55;\n\tobjects = {\n' + ''.join('\t\t' + o + '\n' for o in objs) + '\t};\n\trootObject = ' + i(41) + ';\n}\n')
with zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED) as z:
    for d, _, fs in os.walk(P):
        if 'xcuserdata' in d: continue
        for f in sorted(fs): p = os.path.join(d, f); z.write(p, os.path.join('Rivals Xcode', os.path.relpath(p, P)))
print(sys.argv[1], os.path.getsize(sys.argv[1]))
