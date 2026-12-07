"""cmpsave.py save.json ldump.txt x0 y0 : compare saved tiles against a fresh LDump"""
import sys, json
from collections import Counter
d = json.load(open(sys.argv[1])); x0, y0 = int(sys.argv[3]), int(sys.argv[4])
rows = [l.split() for l in open(sys.argv[2])]
n = bad = 0; c = Counter(); tb = 0
for y, r in enumerate(rows):
    for x, v in enumerate(r):
        k = '%d,%d' % (x0 + x, y0 + y)
        if k not in d: continue
        n += 1
        if d[k] != v:
            bad += 1; c[(v, d[k])] += 1
            if d[k].split('|')[0] != v.split('|')[0]: tb += 1
print('compared', n, 'differ', bad, 'tile differ', tb)
for k, v in c.most_common(25): print(v, k[0], '-> save', k[1])
