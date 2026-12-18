#!/usr/bin/env python3
"""Quickly check whether a new Necesse.jar changed any data the map viewer uses.

    python3 maintaining/tools/scripts/version_check.py [--jar /path/to/Necesse.jar] [--work /path/to/work]

Compiles maintaining/tools/java/*.java, runs the game's own exporters against Necesse.jar
(RegIds, ColorTable, ItemList, Dump, GPDump, GPSets, SetExport2, LootExport, OresExport),
and diffs every output against the repo's data/*.js files.

Works on Windows, Linux and macOS (auto-detects Necesse's bundled JRE and a system/IDE javac).
Exits 0 when all checked data matches, or 1 if any real differences are found.
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, zipfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.dirname(SCRIPT_DIR)
REPO_DIR = os.path.dirname(os.path.dirname(TOOLS_DIR))
JAVA_SRC_DIR = os.path.join(TOOLS_DIR, 'java')


def find_jar(explicit):
    if explicit:
        return explicit
    env_jar = os.environ.get('NECESSE_JAR')
    if env_jar and os.path.isfile(env_jar):
        return env_jar
    candidates = [
        r'C:\Program Files (x86)\Steam\steamapps\common\Necesse\Necesse.jar',
        r'C:\Program Files\Steam\steamapps\common\Necesse\Necesse.jar',
        os.path.expanduser('~/.local/share/Steam/steamapps/common/Necesse/Necesse.jar'),
        os.path.expanduser('~/.steam/steam/steamapps/common/Necesse/Necesse.jar'),
        os.path.expanduser('~/Library/Application Support/Steam/steamapps/common/Necesse/Necesse.jar'),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    return None


def find_java(jar_path, explicit):
    if explicit:
        return explicit
    ext = '.exe' if os.name == 'nt' else ''
    bundled = os.path.join(os.path.dirname(jar_path), 'jre', 'bin', 'java' + ext)
    if os.path.isfile(bundled):
        return bundled
    return shutil.which('java')


def find_javac(explicit):
    if explicit:
        return explicit
    c = shutil.which('javac')
    if c:
        return c
    java_home = os.environ.get('JAVA_HOME')
    ext = '.exe' if os.name == 'nt' else ''
    if java_home:
        p = os.path.join(java_home, 'bin', 'javac' + ext)
        if os.path.isfile(p):
            return p
    if os.name == 'nt':
        patterns = [
            r'C:\Program Files\Java\jdk*\bin\javac.exe',
            r'C:\Program Files\Eclipse Adoptium\jdk*\bin\javac.exe',
            r'C:\Program Files\Microsoft\jdk*\bin\javac.exe',
            r'C:\Program Files\JetBrains\*\jbr\bin\javac.exe',
        ]
        for pat in patterns:
            matches = sorted(glob.glob(pat), reverse=True)
            if matches:
                return matches[0]
    return None


def detect_game_version(jar_path):
    with zipfile.ZipFile(jar_path) as z:
        names = z.namelist()
        version = 'unknown'
        if 'necesse/engine/GameInfo.class' in names:
            raw = z.read('necesse/engine/GameInfo.class')
            m = re.search(rb'(\d+\.\d+(?:\.\d+)?)', raw)
            if m:
                version = m.group(1).decode('ascii')
        counts = {
            'WorldPresets': sum(1 for n in names if n.startswith('necesse/engine/world/worldPresets/') and n.endswith('.class') and '$' not in n),
            'Biomes': sum(1 for n in names if n.startswith('necesse/level/maps/biomes/') and n.endswith('Biome.class') and '$' not in n),
            'PresetSets': sorted(os.path.basename(n)[:-6] for n in names if n.startswith('necesse/level/maps/presets/set/') and n.endswith('.class') and '$' not in n and not n.endswith('/PresetSet.class')),
        }
    return version, counts


def load_nmv_js(repo_dir, fname):
    txt = open(os.path.join(repo_dir, 'data', fname), encoding='utf-8').read()
    m = re.search(r'=\s*(\{.*\}|\[.*\])\s*;?\s*$', txt, re.S)
    if not m:
        raise ValueError(f'Could not parse JSON payload in data/{fname}')
    return json.loads(m.group(1))


def run_java(java_bin, cp, cls, args, cwd, stdout_path=None):
    cmd = [java_bin, '-cp', cp, cls] + list(args)
    if stdout_path:
        with open(stdout_path, 'wb') as out:
            r = subprocess.run(cmd, cwd=cwd, stdout=out, stderr=subprocess.PIPE)
    else:
        r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        err = r.stderr.decode('utf-8', 'replace')[-600:]
        raise RuntimeError(f'{cls} failed (exit {r.returncode}):\n{err}')


def main():
    ap = argparse.ArgumentParser(description='Diff a Necesse.jar against necesse-map-viewer data/*.js')
    ap.add_argument('--jar', help='Path to Necesse.jar (auto-detected if omitted)')
    ap.add_argument('--java', help='Path to java binary (defaults to Necesse bundled JRE)')
    ap.add_argument('--javac', help='Path to javac binary (auto-detected if omitted)')
    ap.add_argument('--work', help='Work folder for compiled classes and exports (temp dir if omitted)')
    ap.add_argument('--repo', default=REPO_DIR, help='Path to necesse-map-viewer repo')
    args = ap.parse_args()

    jar_path = find_jar(args.jar)
    if not jar_path or not os.path.isfile(jar_path):
        sys.exit('Could not find Necesse.jar. Pass --jar /path/to/Necesse.jar or set NECESSE_JAR.')
    java_bin = find_java(jar_path, args.java)
    javac_bin = find_javac(args.javac)
    if not java_bin or not javac_bin:
        sys.exit(f'Need both java ({java_bin}) and javac ({javac_bin}). Pass --java/--javac if not in PATH.')

    version, counts = detect_game_version(jar_path)
    print(f'Necesse.jar : {jar_path} (detected version: {version})')
    print(f'Classes     : {counts["WorldPresets"]} WorldPresets, {counts["Biomes"]} Biomes, {len(counts["PresetSets"])} PresetSets')
    print(f'Java / javac: {java_bin} | {javac_bin}')

    cleanup = False
    if args.work:
        work = os.path.abspath(args.work)
    else:
        work = tempfile.mkdtemp(prefix='nmv_check_')
        cleanup = True

    try:
        cls_dir = os.path.join(work, 'classes')
        run_dir = os.path.join(work, 'run')
        port_dir = os.path.join(work, 'port')
        for d in (cls_dir, run_dir, port_dir):
            os.makedirs(d, exist_ok=True)

        java_files = sorted(glob.glob(os.path.join(JAVA_SRC_DIR, '*.java')))
        print(f'Compiling {len(java_files)} Java tools (--release 17)...', flush=True)
        r = subprocess.run([javac_bin, '--release', '17', '-nowarn', '-d', cls_dir, '-cp', jar_path] + java_files,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0:
            sys.exit('javac failed:\n' + r.stderr.decode('utf-8', 'replace'))

        cp = cls_dir + os.pathsep + jar_path
        print('Running exporters against Necesse.jar...', flush=True)
        run_java(java_bin, cp, 'RegIds', [], run_dir, stdout_path=os.path.join(work, 'regids.txt'))
        run_java(java_bin, cp, 'ColorTable', [], run_dir)
        run_java(java_bin, cp, 'ItemList', [], run_dir)
        run_java(java_bin, cp, 'Dump', [], run_dir)
        run_java(java_bin, cp, 'GPDump', [os.path.join(work, 'gpdata.json')], run_dir)
        run_java(java_bin, cp, 'GPSets', [os.path.join(work, 'gpsets.json')], run_dir)
        run_java(java_bin, cp, 'SetExport2', [os.path.join(work, 'sets.json'), ','.join(counts['PresetSets'])], run_dir)
        run_java(java_bin, cp, 'LootExport', [], run_dir)
        run_java(java_bin, cp, 'OresExport', [], run_dir)

        total_diffs = 0
        print('\n=== Comparison against data/*.js ===')

        # 1. saveColors.js (tiles, objects, liquids & map colors)
        sc_old = load_nmv_js(args.repo, 'saveColors.js')
        sc_new = json.load(open(os.path.join(port_dir, 'colortable.json'), encoding='utf-8'))
        sc_diffs = 0
        for k in ('tiles', 'objects'):
            om, nm = sc_old[k], sc_new[k]
            added, removed = sorted(set(nm) - set(om)), sorted(set(om) - set(nm))
            changed = sorted(x for x in set(om) & set(nm) if om[x] != nm[x])
            if added or removed or changed:
                sc_diffs += len(added) + len(removed) + len(changed)
                print(f'  [DIFF] saveColors.{k}: +{len(added)} -{len(removed)} ~{len(changed)}')
                if added: print('         added  :', added[:20])
                if removed: print('         removed:', removed[:20])
                if changed: print('         changed:', changed[:10])
        if sc_old.get('liquids') != sc_new.get('liquids'):
            sc_diffs += 1
            print(f'  [DIFF] saveColors.liquids: {sc_old.get("liquids")} -> {sc_new.get("liquids")}')
        if sc_diffs == 0:
            print(f'  [OK]   saveColors.js : {len(sc_new["tiles"])} tiles, {len(sc_new["objects"])} objects, liquids identical')
        total_diffs += sc_diffs

        # 2. items.js
        it_old = set(load_nmv_js(args.repo, 'items.js')['name'].keys())
        it_new = {l.split('\t')[0] for l in open(os.path.join(run_dir, 'items.tsv'), encoding='utf-8') if l.strip()}
        added, removed = sorted(it_new - it_old), sorted(it_old - it_new)
        if added or removed:
            total_diffs += len(added) + len(removed)
            print(f'  [DIFF] items.js      : +{len(added)} -{len(removed)}')
            if added: print('         added  :', added[:25])
            if removed: print('         removed:', removed[:25])
        else:
            print(f'  [OK]   items.js      : {len(it_new)} items identical')

        # 3. constants.js
        c_old = load_nmv_js(args.repo, 'constants.js')
        c_new = json.load(open(os.path.join(port_dir, 'constants.json'), encoding='utf-8'))
        c_diffs = [k for k in c_new if c_old.get(k) != c_new[k]]
        if c_diffs:
            total_diffs += len(c_diffs)
            print(f'  [DIFF] constants.js  : changed keys {c_diffs}')
        else:
            print(f'  [OK]   constants.js  : all {len(c_new)} noise/biome tables identical')

        # 4. gpData.js (data & sets)
        gp_old = load_nmv_js(args.repo, 'gpData.js')
        gp_new = json.load(open(os.path.join(work, 'gpdata.json'), encoding='utf-8'))
        gps_new = json.load(open(os.path.join(work, 'gpsets.json'), encoding='utf-8'))
        for lst in gps_new.values():
            for e in lst:
                e.pop('tester', None)

        gp_diffs = 0
        for k in sorted(set(gp_old['data']) | set(gp_new)):
            o, n = gp_old['data'].get(k), gp_new.get(k)
            if not o or not n or o['ppr'] != n['ppr'] or len(o['list']) != len(n['list']):
                gp_diffs += 1
                print(f'  [DIFF] gpData.data[{k}] header/count changed')
                continue
            for i, (oi, ni) in enumerate(zip(o['list'], n['list'])):
                norm = {
                    'c': ni['cls'].replace('GenerationPreset', ''),
                    't': ni['t'],
                    'b': ni.get('biomes'),
                    'a': ni.get('att'),
                    'f': (1 if ni.get('mx') else 0) | (2 if ni.get('my') else 0) | (4 if ni.get('rot') else 0),
                }
                for fld in ('chk', 'set'):
                    if fld in ni and isinstance(ni[fld], str):
                        s = ni[fld].strip()
                        norm[fld] = [x.strip() for x in s[1:-1].split(',') if x.strip()] if s.startswith('[') and s.endswith(']') else s
                for fk in oi:
                    if fk == 'p':
                        continue
                    v = norm[fk] if fk in norm else ni.get(fk)
                    if oi[fk] != v:
                        gp_diffs += 1
                        print(f'  [DIFF] gpData.data[{k}][{i}] ({oi.get("c")}).{fk}: {oi[fk]} -> {v}')

        gps_diffs = 0
        order_only = 0
        for k in sorted(set(gp_old['sets']) | set(gps_new)):
            ol, nl = gp_old['sets'].get(k, []), gps_new.get(k, [])
            if len(ol) != len(nl):
                gps_diffs += 1
                print(f'  [DIFF] gpData.sets[{k}] len {len(ol)} -> {len(nl)}')
                continue
            for i, (oi, ni) in enumerate(zip(ol, nl)):
                if set(oi) != set(ni):
                    gps_diffs += 1
                    print(f'  [DIFF] gpData.sets[{k}][{i}] keys changed')
                    continue
                for fk in oi:
                    if oi[fk] != ni[fk]:
                        if isinstance(oi[fk], list) and isinstance(ni[fk], list) and sorted(oi[fk]) == sorted(ni[fk]):
                            order_only += 1
                        else:
                            gps_diffs += 1
                            print(f'  [DIFF] gpData.sets[{k}][{i}].{fk}: {oi[fk]} -> {ni[fk]}')
        if gp_diffs == 0 and gps_diffs == 0:
            note = f' ({order_only} JVM HashSet order-only diffs ignored)' if order_only else ''
            print(f'  [OK]   gpData.js     : data & sets identical{note}')
        total_diffs += gp_diffs + gps_diffs

        # 5. presetSets.js (compare by resolved tile/object names so 1.3.3 IDs match newer registries)
        t_new, o_new = {}, {}
        for line in open(os.path.join(work, 'regids.txt'), encoding='utf-8', errors='replace'):
            parts = line.strip().split(' ')
            if len(parts) == 3:
                if parts[0] == 'T': t_new[int(parts[1])] = parts[2]
                elif parts[0] == 'O': o_new[int(parts[1])] = parts[2]
        v_old = load_nmv_js(args.repo, 'village.js')
        t_old = {i: n for i, n in enumerate(v_old['tiles'])}
        o_old = {i: n for i, n in enumerate(v_old['objects'])}

        def resolve_ops(ops, tmap, omap, is_crop):
            out = []
            for idx_op, op in enumerate(ops):
                tag = op[0]
                if tag == 'o':
                    # CropSet's 2nd array holds seed item IDs, not object IDs
                    if is_crop and idx_op == 1:
                        out.append(['item_ids', len(op) - 1])
                    else:
                        out.append(['o'] + [omap.get(x, f'?{x}') for x in op[1:]])
                elif tag == 't':
                    out.append(['t'] + [tmap.get(x, f'?{x}') for x in op[1:]])
                elif tag == 'n':
                    if op[1] is None:
                        out.append(['n', None])
                    else:
                        out.append(['n', [{'cls': e['cls'], 'ref': e['ref'], 'ops': resolve_ops(e['ops'], tmap, omap, False)} for e in op[1]]])
                else:
                    out.append(op)
            return out

        ps_old = load_nmv_js(args.repo, 'presetSets.js')['sets']
        ps_new = json.load(open(os.path.join(work, 'sets.json'), encoding='utf-8'))['sets']
        ps_added, ps_removed = sorted(set(ps_new) - set(ps_old)), sorted(set(ps_old) - set(ps_new))
        ps_changed = []
        for k in sorted(set(ps_old) & set(ps_new)):
            is_crop = k.startswith('CropSet.')
            if resolve_ops(ps_old[k]['ops'], t_old, o_old, is_crop) != resolve_ops(ps_new[k]['ops'], t_new, o_new, is_crop):
                ps_changed.append(k)
        if ps_added or ps_removed or ps_changed:
            total_diffs += len(ps_added) + len(ps_removed) + len(ps_changed)
            print(f'  [DIFF] presetSets.js : +{len(ps_added)} -{len(ps_removed)} ~{len(ps_changed)}')
            if ps_added: print('         added  :', ps_added[:20])
            if ps_removed: print('         removed:', ps_removed[:20])
            if ps_changed: print('         changed:', ps_changed[:20])
        else:
            print(f'  [OK]   presetSets.js : all {len(ps_old)} PresetSets identical by name')

        # 6. loot.js (LootExport + OresExport)
        lt_old = load_nmv_js(args.repo, 'loot.js')['tables']
        lt_new = json.load(open(os.path.join(run_dir, 'loot.json'), encoding='utf-8'))['tables']
        ores_new = json.load(open(os.path.join(run_dir, 'ores.json'), encoding='utf-8')).get('tables', {})
        merged_new = dict(lt_new)
        merged_new.update(ores_new)
        lt_diffs = 0
        for k, v in lt_old.items():
            if k == 'desertTempleChest':
                continue  # hand-assembled in viewer from DesertTemplePreset
            if k not in merged_new:
                lt_diffs += 1
                print(f'  [DIFF] loot.js table missing in game: {k}')
            elif merged_new[k] != v:
                lt_diffs += 1
                print(f'  [DIFF] loot.js table changed: {k}')
        if lt_diffs == 0:
            print(f'  [OK]   loot.js       : all {len(lt_old) - (1 if "desertTempleChest" in lt_old else 0)} exported loot tables identical')
        total_diffs += lt_diffs

        print('\nResult:', 'NO DATA CHANGES DETECTED' if total_diffs == 0 else f'{total_diffs} DIFFERENCE(S) FOUND')
        sys.exit(0 if total_diffs == 0 else 1)
    finally:
        if cleanup:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main()
