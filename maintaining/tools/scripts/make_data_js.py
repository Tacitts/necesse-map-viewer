#!/usr/bin/env python3
"""Turn exported game data (JSON) into the repo's data/*.js files.

    NMV_WORK=<work folder> python3 make_data_js.py <repo folder>

Reads the JSON files below from <work folder>/port/ and writes <repo>/data/<name>.js, one top-level
key per line, in the form the viewer loads: window.NMV_DATA.<name> = {...};
Only the files that exist are written, so you can regenerate just the ones you changed.
The item atlas inside items.json is written out as <repo>/images/items.png.
"""
import base64, json, os, sys

W = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/port/'
REPO = sys.argv[1]


def load(*names):
    for n in names:
        if os.path.exists(W + n): return json.load(open(W + n, encoding='utf-8'))
    return None


def write(name, obj, comment):
    if isinstance(obj, dict):
        body = '{\n' + ',\n'.join(json.dumps(k) + ': ' + json.dumps(v, ensure_ascii=False, separators=(',', ':')) for k, v in obj.items()) + '\n}'
    else:
        body = json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(REPO, 'data', name + '.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('// ' + comment + '\nwindow.NMV_DATA = window.NMV_DATA || {};\nNMV_DATA.' + name + ' = ' + body + ';\n')
    print('wrote data/%s.js' % name)


simple = [('constants', ('constants.json',), 'World generator constants: noise tables, biome tickets, palettes.'),
          ('presets', ('presetdata.min.json', 'presetdata.json'), "Structure presets: the tiles and objects of the game's fixed structure pieces."),
          ('presetSets', ('setdata.min.json', 'setdata.json'), 'Material sets used to restyle presets (walls, floors, furniture per biome).'),
          ('village', ('villagedata.min.json', 'villagedata.json'), 'Village pieces, tile and object names and object flags.'),
          ('loot', ('lootdata.min.json', 'lootdata.json'), 'Loot tables for generated chests.'),
          ('saveColors', ('colortable.json',), 'Map colours of every tile and object, as the game draws its map.'),
          ('names', ('tilenames.json',), 'English names of tiles, objects and items.')]
for name, files, comment in simple:
    d = load(*files)
    if d is not None: write(name, d, comment)

r = load('biomerules.json')
if r is not None:
    for k in r['rules']: r['rules'][k] = [x for x in r['rules'][k] if x['op'] != 'raw']   # 'raw' rules are notes, not used by the viewer
    write('biomeRules', r, 'Biome decoration rules (what each biome places, and where).')

gd, gs, gp = load('gpdata.min.json', 'gpdata.json'), load('gpsets.min.json', 'gpsets.json'), load('gpspec.min.json', 'gpspec.json')
if gd is not None and gs is not None and gp is not None:
    for lst in gs.values():
        for e in lst: e.pop('tester', None)
    write('gpData', {'data': gd, 'sets': gs, 'spec': gp}, 'Generation presets (surface structures such as chapels and cemeteries).')

it = load('items.json')
if it is not None:
    with open(os.path.join(REPO, 'images', 'items.png'), 'wb') as f: f.write(base64.b64decode(it['atlas'].split(',', 1)[1]))
    it['atlas'] = 'images/items.png'
    write('items', it, 'Item icons: positions in images/items.png and names.')
