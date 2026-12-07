#!/usr/bin/env python3
"""List what changed between two game versions.

    python3 jardiff.py <old Necesse.jar> <new Necesse.jar>

Compares every entry of the two jars by CRC and prints the changed, added and removed classes,
leaving out inner classes ($1, $Foo) so the list stays short. Then decompile only the classes that
matter for the map (see MAINTAINING.md) with jdec.py and diff old against new.
"""
import sys, zipfile

old, new = (zipfile.ZipFile(p) for p in sys.argv[1:3])
A = {i.filename: i.CRC for i in old.infolist()}
B = {i.filename: i.CRC for i in new.infolist()}
outer = lambda n: '$' not in n.rsplit('/', 1)[-1]
for title, names in (('changed', [n for n in A if n in B and A[n] != B[n]]),
                     ('added', [n for n in B if n not in A]),
                     ('removed', [n for n in A if n not in B])):
    names = sorted(n for n in names if outer(n))
    print('== %s (%d)' % (title, len(names)))
    for n in names: print('  ' + n)
