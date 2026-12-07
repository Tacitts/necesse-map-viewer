# Parse the biomes' generation rules from the decompiled code into port/biomerules.json
import re, json
import os
S = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/'   # the work folder; see ../README.md
out = {'veins': {}, 'rules': {}}
for b in ['Forest', 'Plains', 'Desert', 'Swamp', 'Snow']:
    src = open(S + 'v14/dec/bi/%sBiome.txt' % b).read()
    for m in re.finditer(r'addRandom(Simplex)?VeinsBranch\("(\w+)", ([^)]*)\);', src):
        args = [a.strip().rstrip('f') for a in m.group(3).split(',')]
        out['veins'][m.group(2)] = {'kind': 'simplex' if m.group(1) else 'random', 'args': [float(a) for a in args]}
    for lvl, meth in (('surface', 'Surface'), ('cave', 'Cave'), ('deepcave', 'DeepCave')):
        body = src[src.index('public void generateRegion%sTerrain(' % meth):]
        body = body[:body.index('\n  return;')]
        lines = body.split('\n')[2:]
        rules = []; var = {}
        i = 0
        while i < len(lines):
            l = lines[i].strip(); i += 1
            m = re.match(r'(v\d+) = TileRegistry\.(\w+);', l)
            if m: var[m.group(1)] = ('tilefield', m.group(2)); continue
            m = re.match(r'(v\d+) = ObjectRegistry\.getObject\("(\w+)"\);', l)
            if m: var[m.group(1)] = ('obj', m.group(2)); continue
            if l.startswith('v1.updateLiquidManager'): rules.append({'op': 'liquid'}); continue
            if 'startPlace' not in l: rules.append({'op': 'raw', 'src': l}); continue
            r = {'op': 'place', 'tests': []}
            m = re.match(r'v2\.startPlaceOnVein\(this, v1, v3, "(\w+)"\)', l)
            if m: r['vein'] = m.group(1)
            for t in re.finditer(r'\.(onlyOnTile|onlyOnObject|chance|chancePerRegion|isSurfaceOcean|onlyOnWater|notOnWater|notOnBeach|testTileID|test)\(([^()]*(?:\([^()]*\)[^()]*)*)\)', l):
                k, a = t.group(1), t.group(2)
                if k in ('chance', 'chancePerRegion'): r['tests'].append([k, float(a.rstrip('d'))])
                elif k == 'onlyOnTile':
                    a = var.get(a, ('tilefield', a.replace('TileRegistry.', '')))[1]; r['tests'].append(['tile', a])
                elif k == 'onlyOnObject':
                    a = a.replace('ObjectRegistry.', '').strip('"'); r['tests'].append(['object', a])
                elif k == 'testTileID': r['tests'].append(['tilefn', re.search(r'lambda\$\w+\$(\d+)', a).group(1), var.get(re.search(r'\((v\d+)\)', a).group(1), ('', ''))[1]])
                elif k == 'test':
                    lm = re.search(r'LAMBDA\[\w+::(lambda\$\w+\$\d+)\]', a)
                    if lm:   # a static test method: named after what it calls
                        body = src[src.index('private static boolean ' + lm.group(1) + '('):]; body = body[:body.index('\n\n')]
                        r['tests'].append(['testfn', re.search(r'this\.(\w+)\(', body).group(1)])
                    else: r['tests'].append(['testclass', re.search(r'new (\w+\$\d+)', a).group(1)])
                else: r['tests'].append([k])
            m = re.search(r'\.(placeObjectForcedRandomRotation|placeObjectRandomRotation|placeObjectForced|placeObjectFruitGrower|placeObjectEntity|placeObject|placeTile|placeCrates|placeMob|customPlace)\((.*)\);$', l)
            k, a = m.group(1), m.group(2)
            if k == 'placeTile': r['place'] = ['tile', var.get(a, ('tilefield', a.replace('TileRegistry.', '')))[1]]
            elif k == 'placeCrates':
                n = int(re.search(r'new String\[(\d+)\]', a).group(1)); names = []
                for j in range(n): names.insert(0, re.search(r'"(\w+)"', rules[-1 - j]['src']).group(1) if False else None)
                r['place'] = ['crates', n]
            elif k == 'placeMob': r['place'] = ['mob']
            elif k == 'customPlace': r['place'] = ['custom', re.search(r'new (\w+\$\d+)', a).group(1), [var[v][1] for v in re.findall(r'(v\d+)', a.split('this', 1)[1])]]
            elif k == 'placeObjectEntity': r['place'] = ['entity', re.search(r'"(\w+)"', a).group(1), re.search(r'lambda\$\w+\$(\d+)', a).group(1)]
            else: r['place'] = [k, re.search(r'"(\w+)"', a).group(1) if '"' in a else a]
            rules.append(r)
        # crates: the names are in the "new String[n][j] = ..." lines just before
        fixed = []
        for r in rules:
            if r['op'] == 'raw':
                m = re.match(r'new String\[\d+\]\[(\d+)\] = "(\w+)";', r['src'])
                if m: fixed.append({'op': 'crate', 'name': m.group(2)}); continue
                fixed.append(r); continue
            if r.get('place', [''])[0] == 'crates':
                names = []
                while fixed and fixed[-1].get('op') == 'crate': names.insert(0, fixed.pop()['name'])
                r['place'] = ['crates', names]
            fixed.append(r)
        out['rules'][b + ':' + lvl] = fixed
# GrassObject placement rules (density, valid tiles, organic), isGrass for every object, fruit max stages
d2 = json.load(open(S + 'decoflags2.json'))
out['grass'] = {n: [v['density'], v['valid'] or [], bool(v['organic']), v['cls']] for n, v in d2.items() if v['density'] is not None}
out['isGrass'] = sorted(n for n, v in d2.items() if v['isGrass'])
out['isTree'] = sorted(n for n, v in d2.items() if v['isTree'])
out['classes'] = {n: v['cls'] for n, v in d2.items()}
out['maxStage'] = {n: int(v['maxStage']) for n, v in d2.items() if 'maxStage' in v}
# field-name -> string-ID maps, multi-tile footprints, canPlace flags and tile properties
oi = json.load(open(S + 'objinfo.json')); df = json.load(open(S + 'decoflags.json'))
out['tilefields'] = oi['tiles']; out['objfields'] = oi['objfields']
out['multi'] = {}
for n, v in oi['objects'].items():
    m = re.match(r'(\w+) (\d+)x(\d+) x(\d+) y(\d+)', v['mt'])
    if m and (m.group(1) != 'MultiTile' or m.group(2) != '1' or m.group(3) != '1'):
        out['multi'][n] = [m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))]
out['flags'] = {n: [bool(v['liq']), bool(v['shore']), v['grow'].split() if v['grow'] else [], bool(v['isGrass'])] for n, v in df['objects'].items()}
out['liquidTiles'] = [t for t, v in df['tiles'].items() if v[0]]
out['organicTiles'] = [t for t, v in df['tiles'].items() if v[3]]
out['tileOverrides'] = {t: [v[1], v[2]] for t, v in df['tiles'].items() if v[1] or v[2]}
json.dump(out, open(S + 'port/biomerules.json', 'w'), indent=0)
for k, rs in out['rules'].items():
    for r in rs:
        if r['op'] != 'place' and r['op'] != 'liquid': print(k, r)
objs = sorted({r['place'][1] for rs in out['rules'].values() for r in rs if r.get('op') == 'place' and r['place'][0] not in ('tile', 'crates', 'mob', 'custom')})
print(len(out['veins']), 'veins;', sum(len(v) for v in out['rules'].values()), 'rules;', len(objs), 'objects')
print(' '.join(objs))
print({tuple(t[0] for t in r['tests']) for rs in out['rules'].values() for r in rs if r.get('op') == 'place'})
