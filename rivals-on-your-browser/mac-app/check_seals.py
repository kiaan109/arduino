"""Checks every signature seal in a .app the way macOS does: program pages, Info.plist, resource lists and nested code."""
import hashlib, os, plistlib, struct, sys
app = sys.argv[1]; bad = []; count = dict(programs=0, bundles=0, files=0)
def slices(b):
    if b[:4] == b'\xca\xfe\xba\xbe': return [b[o:o + s] for _, _, o, s, _ in (struct.unpack('>5I', b[8 + i * 20:28 + i * 20]) for i in range(struct.unpack('>I', b[4:8])[0]))]
    return [b] if b[:4] == b'\xcf\xfa\xed\xfe' else []
def directories(m):
    n = struct.unpack('<I', m[16:20])[0]; o = 32
    for _ in range(n):
        c, l = struct.unpack('<II', m[o:o + 8])
        if c == 0x1d: so, sl = struct.unpack('<II', m[o + 8:o + 16]); break
        o += l
    else: return []
    s = m[so:so + sl]; k = struct.unpack('>I', s[8:12])[0]; out = []
    for i in range(k):
        t, p = struct.unpack('>II', s[12 + i * 8:20 + i * 8])
        if s[p:p + 4] == b'\xfa\xde\x0c\x02': L = struct.unpack('>I', s[p + 4:p + 8])[0]; out.append(s[p:p + L])
    return out
def program(path, info=None, res=None):
    got = []
    for m in slices(open(path, 'rb').read()):
        ds = directories(m)
        if not ds: bad.append(('unsigned', path)); continue
        for d in ds:
            ho, _, ns, nc, limit = struct.unpack('>5I', d[16:36]); size, kind, _, page = d[36:40]; H = {1: hashlib.sha1, 2: hashlib.sha256}[kind]; P = 1 << page
            for i in range(nc):
                if H(m[i * P:min((i + 1) * P, limit)]).digest()[:size] != d[ho + i * size:ho + (i + 1) * size]: bad.append(('page', path, i)); break
            for slot, data in ((1, info), (3, res)):
                if data is not None and (ns < slot or H(data).digest()[:size] != d[ho - slot * size:ho - (slot - 1) * size]): bad.append(('slot %d' % slot, path))
            got.append(H(d).digest()[:20])
    count['programs'] += 1; return got
seen = {}
def code(p):
    if p in seen: return seen[p]
    if not os.path.isdir(p): seen[p] = program(p); return seen[p]
    top = p + '/Contents' if os.path.isdir(p + '/Contents') else p
    if top == p and os.path.exists(p + '/Versions/Current'): top = os.path.realpath(p + '/Versions/Current')
    ip = top + ('/Info.plist' if top.endswith('Contents') else '/Resources/Info.plist'); info = open(ip, 'rb').read(); exe = plistlib.loads(info)['CFBundleExecutable']
    rb = open(top + '/_CodeSignature/CodeResources', 'rb').read(); R = plistlib.loads(rb); listed = set()
    for rel, e in R['files2'].items():
        q = os.path.join(top, rel); e = e if isinstance(e, dict) else {'hash2': e}; listed.add(rel); count['files'] += 1
        if 'symlink' in e:
            if not os.path.islink(q) or os.readlink(q) != e['symlink']: bad.append(('link', q))
        elif 'cdhash' in e:
            if e['cdhash'] not in code(q): bad.append(('nested', q))
        elif 'hash2' in e and hashlib.sha256(open(q, 'rb').read()).digest() != e['hash2']: bad.append(('file', q))
    main = top + ('/MacOS/' if top.endswith('Contents') else '/') + exe
    for d, dirs, fs in os.walk(top):
        for f in fs + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            r = os.path.relpath(os.path.join(d, f), top)
            if r.startswith('_CodeSignature') or os.path.join(top, r) == main or r in ('Info.plist', 'PkgInfo', 'Resources/Info.plist') and r != 'Resources/Info.plist' or f == '.DS_Store': continue
            if r not in listed and not any(r.startswith(x + '/') for x in listed): bad.append(('not sealed', os.path.join(top, r)))
    count['bundles'] += 1; seen[p] = program(main, info, rb); return seen[p]
code(app)
for d, _, fs in os.walk(app):
    for f in fs:
        q = os.path.join(d, f)
        if not os.path.islink(q) and open(q, 'rb').read(4) in (b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe'): program(q)
print('seals:', count, 'problems:', len(bad))
for b in bad[:20]: print(' ', *b)
sys.exit(bool(bad))
