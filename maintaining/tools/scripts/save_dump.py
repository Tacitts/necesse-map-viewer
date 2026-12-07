"""savedump.py <extracted world dir> <level> -> prints JSON {"x,y": "tile|obj"} for every saved tile (chunk coords *16)."""
import sys, re, glob, gzip, zlib, base64, json, os
root, level = sys.argv[1], sys.argv[2]
def rd(p):
    d = open(p, 'rb').read()
    for f in (gzip.decompress, zlib.decompress, lambda x: zlib.decompress(x, -15), lambda x: x):
        try: return f(d).decode('utf-8', 'replace')
        except Exception: pass
def b64(s):
    s = s.replace('-', '+').replace('_', '/'); return base64.b64decode(s + '=' * (-len(s) % 4))
def infl(b):
    for f in (zlib.decompress, lambda x: zlib.decompress(x, -15), gzip.decompress):
        try: return f(b)
        except Exception: pass
def idl(s):
    p = s.strip('[]').split(','); return {int(p[i]): p[i + 1].strip() for i in range(0, len(p) - 1, 2)}
out = {}
for f in glob.glob(os.path.join(root, 'levels/regions', level, '*.dat')):
    text = rd(f)
    for m in re.finditer(r'\n\t(-?\d+)x(-?\d+) = \{([\s\S]*?)\n\t\}', text):
        g = {}
        for line in m.group(3).split('\n'):
            mm = re.match(r'^\t\t(\w+) = (.*?),?$', line)
            if mm: g[mm.group(1)] = mm.group(2)
        if 'tiles' not in g or 'tileIDs' not in g: continue
        tb = infl(b64(g['tiles'])); ob = infl(b64(g['objects'])) if 'objects' in g else None
        if not tb or len(tb) != 512: continue
        tm = idl(g['tileIDs']); om = idl(g['objectIDs']) if 'objectIDs' in g else {}
        cx, cy = int(m.group(1)), int(m.group(2))
        for i in range(256):
            t = int.from_bytes(tb[2*i:2*i+2], 'big', signed=True); o = int.from_bytes(ob[2*i:2*i+2], 'big', signed=True) if ob and len(ob) == 512 else 0
            out['%d,%d' % (cx*16 + (i & 15), cy*16 + (i >> 4))] = tm.get(t, '?') + '|' + (om.get(o, '?') if o > 0 else 'air')
json.dump(out, sys.stdout)
