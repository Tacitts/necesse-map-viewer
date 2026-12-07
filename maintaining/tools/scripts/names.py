import re,math,json,sys
import os
S = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/'
words=set()
for l in open('/usr/share/hunspell/en_US.dic',encoding='latin-1').read().split('\n')[1:]:
    w=l.split('/')[0].strip()
    if w.isalpha() and w.islower() and (len(w)>2 or w in ('a','of','up','on','in','to','ox','ax')): words.add(w)
    fl=l.split('/')[1] if '/' in l else ''
    if w.isalpha() and w.islower() and len(w)>2:
        if 'S' in fl: words.add(w+'s'); words.add(w+'es')
        if 'D' in fl: words.add(w+'d' if w.endswith('e') else w+'ed')
        if 'G' in fl: words.add(w[:-1]+'ing' if w.endswith('e') else w+'ing')
        if 'R' in fl: words.add(w+'r' if w.endswith('e') else w+'er')
GAME="""caveling cavelings necesse mimic goblin goblins piranha slime slimes zombie zombies vinyl dryad dryads glyph glyphs fossil
mycelium tungsten quartz ivy frost frostshard bao sushi spruce willow maple birch pine palm crate coin coins potion potions
enchanting chieftain voidwizard void ammo pouch shard shards essence ore ores sapling saplings frenchhorn
deepstone snowstone swampstone sandstone granite basalt pitchfork boxing glove gun beret mime lifequartz runestone runebound
trinket gauntlet cloak greaves chestplate helmet hood boots robe shirt hat mask arrows arrow bullet bullets sickle katana
bow staff wand tome glaive spear sword axe pickaxe shovel hammer warhammer longsword rapier scythe whip boomerang
ancestor ancestors arachnid pharaoh pharaohs reaper sage gemstone amethyst ruby emerald sapphire topaz obsidian demonic
stonebrick brick bricks spidercastle cryo bio primordial incursion cauldron honeybee queen bee bees beehive apiary
cooked raw roasted pizza pie juice smoothie tea coffee beans pepper chili onion potato carrot cabbage beet beets corn wheat rice tomato eggplant pumpkin strawberry blueberry blackberry lemon banana coconut apple
""".split()
words |= set(GAME)
def seg(s):
    n=len(s); best=[(0,None)]+[(1e9,None)]*n
    for i in range(1,n+1):
        for j in range(max(0,i-20),i):
            w=s[j:i]
            if w in words: cost=best[j][0]+1+ (0 if len(w)>2 else (0.6 if len(w)==2 else 2.5))
            elif w.isdigit(): cost=best[j][0]+0.5
            else: cost=best[j][0]+3+len(w)*1.0
            if cost<best[i][0]: best[i]=(cost,j)
    out=[]; i=n
    while i>0: j=best[i][1]; out.append(s[j:i]); i=j
    return out[::-1]
def pretty(sid):
    parts=[]
    for chunk in re.split(r'[_]+',sid):
        parts+=seg(chunk)
    return ' '.join(p.capitalize() for p in parts if p)
if __name__=='__main__':
    for s in sys.argv[1:]: print(s,'->',pretty(s))
