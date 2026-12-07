"""Remap the 1.4 SetExport2 'sets' (1.4 registry IDs) to the 1.3.3 ID space the viewer's data uses (by string ID)."""
import json, sys
import os
S = os.environ.get('NMV_WORK', os.getcwd()).rstrip('/') + '/'   # the work folder; see ../README.md
def ids(f):
    d = {'T': {}, 'O': {}}
    for l in open(S + f): k, i, n = l.split(); d[k][int(i)] = n
    return d
old, new = ids('v14/ids_old.txt'), ids('v14/ids_new.txt')
oldT = {n: i for i, n in old['T'].items()}; oldO = {n: i for i, n in old['O'].items()}
class Missing(Exception): pass
def mt(v):
    if v < 0: return v
    n = new['T'].get(v) if v < 107 else None
    if n is None or n not in oldT: raise Missing('tile %s %s' % (v, n))
    return oldT[n]
def mo(v):
    if v < 0: return v
    n = new['O'].get(v) if v < 1646 else None
    if n is None or n not in oldO: raise Missing('object %s %s' % (v, n))
    return oldO[n]
OLD = json.load(open(S + 'port/setdata.pre14.json')); NEW = json.load(open(S + 'v14/setdata_new.json'))
def ops(lst):
    out = []
    for e in lst:
        if e[0] == 'o': out.append(['o'] + [mo(v) for v in e[1:]])
        elif e[0] == 't': out.append(['t'] + [mt(v) for v in e[1:]])
        elif e[0] == 'n': out.append(['n', None if e[1] is None else [dict(x, ops=ops(x['ops'])) for x in e[1]]])
        else: out.append(e)
    return out
def field(setname, k, v):
    o = OLD['sets'].get(setname, {}).get('fields', {}).get(k)
    if isinstance(v, bool) or not isinstance(v, (int, list)): return v
    def one(x, kind):
        if x >= (107 if kind == 'T' else 1646):
            WEIRD.append((setname, k, x)); return x
        return mt(x) if kind == 'T' else mo(x)
    if isinstance(v, list):
        kind = 'T' if 'ile' in k or 'floor' in k.lower() else 'O'
        return [one(x, kind) for x in v]
    if o is not None and not isinstance(o, list):
        if v >= 0 and o >= 0 and new['T'].get(v) is not None and new['T'].get(v) == old['T'].get(o): return mt(v)
        if v >= 0 and o >= 0 and new['O'].get(v) is not None and new['O'].get(v) == old['O'].get(o): return mo(v)
    if o is not None and not isinstance(o, list) and o >= 0:   # same kind as before
        kind = 'T' if old['T'].get(o) is not None and old['O'].get(o) is None else ('O' if old['T'].get(o) is None else ('T' if 'ile' in k else 'O'))
    else: kind = 'T' if 'ile' in k else 'O'
    return one(v, kind)
sets = {}; dropped = []; WEIRD = []
for name, s in NEW['sets'].items():
    if name.startswith('CropSet.') and name in OLD['sets']: sets[name] = OLD['sets'][name]; continue   # item IDs
    try: sets[name] = {'fields': {k: field(name, k, v) for k, v in s['fields'].items()}, 'ops': ops(s['ops'])}
    except Missing as e:
        dropped.append((name, str(e)))
        if name in OLD['sets']: sets[name] = OLD['sets'][name]   # unchanged in practice (crop sets hold item IDs)
changed = [k for k in sets if json.dumps(sets[k], sort_keys=True) != json.dumps(OLD['sets'].get(k), sort_keys=True)]
print('weird', WEIRD[:20]); print('sets', len(sets), 'dropped', dropped, 'changed', len(changed))
for k in changed[:40]: print('  ', k, json.dumps(OLD['sets'].get(k))[:160], '\n     ->', json.dumps(sets[k])[:160])
OUT = dict(OLD); OUT['sets'] = sets
json.dump(OUT, open(S + 'port/setdata.json', 'w'), separators=(',', ':'))
