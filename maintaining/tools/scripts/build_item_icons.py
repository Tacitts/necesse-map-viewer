import sys,os,json,base64,io,math,re
import os
S = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/'   # the work folder; see ../README.md
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import names
from PIL import Image
GAMEW="tictactoe fishian arcanic fallen omelette slimeum recall unlabeled firemone kandiru grizz deadwood scrapheap jonas freya bestiary chalice display displays regen".split()
names.words |= set(GAMEW)
def pretty(sid):
    p=names.pretty(sid).split()
    out=[]
    for t in p:
        if t=='S' and out: out[-1]+="'s"
        else: out.append(t)
    return ' '.join(out)
O=S+'res14/out/'
CT=json.load(open(S+'port/colortable.json'))
rows=[l.rstrip('\n').split('\t') for l in open(S+'v14/run/items.tsv')]
def load(p):
    im=Image.open(p).convert('RGBA'); w,h=im.size
    if w!=h:
        m=min(w,h); im=im.crop((0,0,m,m)) if w>h else im.crop((0,0,w,w))
    if im.size!=(32,32): im=im.resize((32,32),Image.NEAREST)
    return im
icons=[]; idx={}; swatch={}; nm={}
def ex(f): return os.path.exists(O+f)
def tilecrop(base):
    # a tile item shows the tile: the first fully opaque 32x32 cell of its texture
    for f in ('tiles_%s_splat.png' % base, 'tiles_%s.png' % base):
        if not ex(f): continue
        im = Image.open(O + f).convert('RGBA'); a = im.split()[3]; best = None
        for cy in range(0, im.height - 31, 32):
            for cx in range(0, im.width - 31, 32):
                n = sum(1 for v in a.crop((cx, cy, cx + 32, cy + 32)).get_flattened_data() if v > 200)
                if best is None or n > best[0]: best = (n, cx, cy)
        return (f, best[2], best[1])
    return None
def fallback(sid, obj):
    s = obj or sid
    m = re.match(r'wild(\w+)$', s) or re.match(r'(mushroom)\d+$', s)   # wild crops and mushroom stages: their crop sheet
    if m and ex('objects_%s.png' % m.group(1)) and Image.open(O + 'objects_%s.png' % m.group(1)).size[1] >= 64: return None, ('objects_%s.png' % m.group(1), 32, 0)
    m = re.match(r'(\w+?)(ore)?(ore)?(rocksmall|deep\w*rock|crystalrock|scraprock|slimerock|spiderrock|basaltrock|graniterock|sandstone|snow|swamp|rock)$', s)
    if m:                                                    # ores, shards and essences in rock: the item they drop
        for n in (m.group(1), m.group(1) + 'ore'):
            if ex('items_%s.png' % n): return 'items_%s.png' % n, None
    m = re.match(r'(\w+?)(seed|sprout)\d*$', s)            # crop stages and sprouts: the seed icon on the crop sheet
    if m:
        for base in (m.group(1), m.group(1) + m.group(2)):
            f = 'objects_%s.png' % base
            if ex(f) and Image.open(O + f).size[1] >= 64: return None, (f, 32, 0)
    names = [s, re.sub(r'\d+$', '', s)]
    names += [re.sub(r'(locked|unlocked|open)$', '', n) for n in names]                 # door and gate states
    names += [re.sub(r'foot\d*$', '', n) for n in names]                               # the foot of a double bed
    names += [re.sub(r'(purer|r)$', '', n) for n in names]                              # rock and cluster variants
    m = re.match(r'(\w+?ore)(\w*rock|sandstone|snow|swamp)$', s)                     # ore in rock: the ore
    if m: names.append(m.group(1))
    m = re.match(r'(\w+?)(arrowtrap|flametrap|sawtrap|pressureplate|window|voidtrap|explosivebarreltrap)$', s)
    if m: names.append(m.group(1) + 'wall')                                            # traps sit in a wall
    seen = []
    for n in names:
        if n and n not in seen: seen.append(n)
    for n in seen:
        if ex('items_%s.png' % n): return 'items_%s.png' % n, None
    for n in seen:
        for base in (n, re.sub(r'tile$', '', n)):
            c = tilecrop(base)
            if c: return None, c
    return None, None
def sheet_icon(f, box):
    # one frame of a sprite sheet, trimmed to what is drawn and fitted into 32x32
    im = Image.open(O + f).convert('RGBA').crop(box); bb = im.getbbox()
    if not bb: return None
    im = im.crop(bb); m = max(im.size)
    if m > 32: im = im.resize((max(1, im.width * 32 // m), max(1, im.height * 32 // m)), Image.NEAREST)
    out = Image.new('RGBA', (32, 32)); out.paste(im, ((32 - im.width) // 2, (32 - im.height) // 2)); return out
def special(sid):
    if sid == 'groundcoffee' and ex('objects_coffee.png'): return 'objects_coffee.png', (0, 0, 32, 32)   # cropTexture("coffee")
    if ex('logic_%s.png' % sid): return 'logic_%s.png' % sid, (0, 0, 32, 32)            # logic gates
    m = re.match(r'(butterfly|firefly)\w+$', sid)
    if m and ex('mobs_icons_%s.png' % m.group(1)): return 'mobs_icons_%s.png' % m.group(1), (0, 0, 32, 32)
    if ex('player_holditems_%s.png' % sid): return 'player_holditems_%s.png' % sid, (0, 0, 64, 64)
    if ex('player_armor_%s.png' % sid): return 'player_armor_%s.png' % sid, (0, 128, 64, 192)   # facing down
    if sid == 'wig' and ex('player_hair_wigs.png'): return 'player_hair_wigs.png', (0, 0, 32, 32)
    if ex('mobs_%s.png' % sid) and sid.endswith('boat'): return 'mobs_%s.png' % sid, (0, 0, 64, 64)
    return None
for r in rows:
    sid,cls,obj=r[0],r[1],r[2]
    nm[sid]=pretty(sid)
    cand=['items_%s.png'%sid]
    if obj: cand.append('items_%s.png'%obj)
    m=re.match(r'(\w+?)\d*$',sid)
    if m: cand.append('items_%s.png'%m.group(1))
    if cls=='VinylItem': cand.append('items_vinylbase.png')
    if sid.endswith('spawnitem'): cand.append('mobs_icons_%s.png'%sid[:-9])
    cand.append('mobs_icons_%s.png'%sid)                  # 1.4 panda spawn items are named after the mob
    cand.append('player_weapons_%s.png'%sid)              # items drawn only as a held weapon
    hit=next((c for c in cand if os.path.exists(O+c)),None)
    crop=None
    # crops and their seeds: the object sheet has the crop icon at the top-left and the seed icon below it
    if not hit and sid.startswith('coffeebeans'): crop=('objects_coffee.png', 32)
    elif not hit and sid.endswith('seed') and os.path.exists(O+'objects_%s.png'%sid[:-4]): crop=('objects_%s.png'%sid[:-4], 32)
    elif not hit and os.path.exists(O+'objects_%s.png'%sid) and Image.open(O+'objects_%s.png'%sid).size==(224,64): crop=('objects_%s.png'%sid, 0)
    if crop and len(crop) == 2: crop = (crop[0], crop[1], 0)
    if not hit and not crop: hit, crop = fallback(sid, obj)
    sp = None if (hit or crop) else special(sid)
    if sp:
        key = sp[0] + '#' + ','.join(map(str, sp[1]))
        if key not in idx:
            im = sheet_icon(*sp)
            if im is not None: idx[key] = len(icons); icons.append(im)
        if key in idx: idx[sid] = idx[key]; continue
    if crop:
        key=crop[0]+'@'+str(crop[1])+','+str(crop[2])
        if key not in idx:
            idx[key]=len(icons); icons.append(Image.open(O+crop[0]).convert('RGBA').crop((crop[2],crop[1],crop[2]+32,crop[1]+32)))
        idx[sid]=idx[key]
    elif hit:
        if hit not in idx: idx[hit]=len(icons); icons.append(load(O+hit))
        idx[sid]=idx[hit]
    else:
        col=CT['objects'].get(obj or sid) or CT['tiles'].get(sid)
        if col: swatch[sid]=col
# container objects also need names
for o in CT['objects']:
    if o not in nm: nm[o]=pretty(o)
iconOf={k:v for k,v in idx.items() if not k.endswith('.png') and '@' not in k and '#' not in k}
n=len(icons); cols=48; rowsN=math.ceil(n/cols)
at=Image.new('RGBA',(cols*32,rowsN*32))
for i,im in enumerate(icons): at.paste(im,((i%cols)*32,(i//cols)*32))
buf=io.BytesIO(); at.save(buf,'PNG',optimize=True)
out={'cols':cols,'atlas':'data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode(),'icon':iconOf,'swatch':swatch,'name':nm}
json.dump(out,open(S+'port/items.json','w'),separators=(',',':'))
print('icons',n,'mapped',len(iconOf),'swatch',len(swatch),'none',len(rows)-len(iconOf)-len(swatch),'atlasKB',len(buf.getvalue())//1024,'jsonKB',os.path.getsize(S+'port/items.json')//1024)
