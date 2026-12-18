#!/usr/bin/env python3
"""Run the tile-by-tile (and optional PresetDump / BiomeStack) verification sweep in headless Chrome/Edge.

    python3 maintaining/tools/compare/sweep_browser.py [seed] [--jar /path/to/Necesse.jar] [--all-biomes] [--presets] [--nocache]

Unlike sweep.sh, this needs no Node.js or bash/WSL — only Python 3, Java (javac + java), and Chrome or Edge.
It tests the exact browser JS files (data/*.js and js/generator/*.js) directly against Necesse.jar.
"""
import argparse, glob, http.server, json, os, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.dirname(HERE)
REPO_DIR = os.path.dirname(os.path.dirname(TOOLS_DIR))
JAVA_SRC_DIR = os.path.join(TOOLS_DIR, 'java')

DEFAULT_AREAS = [
    ("surface", 448, 128),
    ("surface", 232, 248),
    ("surface", 40, 700),
    ("surface", -600, 500),
    ("surface", 1200, -900),
    ("cave", 232, 248),
    ("cave", -900, 300),
    ("cave", 700, -1200),
    ("deepcave", 232, 248),
    ("deepcave", -700, -500),
    ("deepcave", 900, 900),
]

# Extra areas on seed LS9oW covering the 5 biome-layer pairs not hit by DEFAULT_AREAS:
# snow surface, plains surface, snow cave, desert cave, swamp deepcave.
EXTRA_BIOME_AREAS = [
    ("surface", -100, -340),
    ("surface", 180, -300),
    ("cave", -100, -340),
    ("cave", -310, 180),
    ("deepcave", 70, -120),
]

PRESET_REGIONS = [(0, 0), (-1, 0), (0, -1), (1, -1)]


def find_jar(explicit):
    if explicit:
        return explicit
    env_jar = os.environ.get('NECESSE_JAR')
    if env_jar and os.path.isfile(env_jar):
        return env_jar
    for p in (
        r'C:\Program Files (x86)\Steam\steamapps\common\Necesse\Necesse.jar',
        r'C:\Program Files\Steam\steamapps\common\Necesse\Necesse.jar',
        os.path.expanduser('~/.local/share/Steam/steamapps/common/Necesse/Necesse.jar'),
        os.path.expanduser('~/.steam/steam/steamapps/common/Necesse/Necesse.jar'),
    ):
        if os.path.isfile(p):
            return p
    return None


def find_java(jar_path, explicit):
    if explicit:
        return explicit
    ext = '.exe' if os.name == 'nt' else ''
    bundled = os.path.join(os.path.dirname(jar_path), 'jre', 'bin', 'java' + ext)
    return bundled if os.path.isfile(bundled) else shutil.which('java')


def find_javac(explicit):
    if explicit:
        return explicit
    c = shutil.which('javac')
    if c:
        return c
    if os.name == 'nt':
        for pat in (
            r'C:\Program Files\Java\jdk*\bin\javac.exe',
            r'C:\Program Files\Eclipse Adoptium\jdk*\bin\javac.exe',
            r'C:\Program Files\Microsoft\jdk*\bin\javac.exe',
            r'C:\Program Files\JetBrains\*\jbr\bin\javac.exe',
        ):
            m = sorted(glob.glob(pat), reverse=True)
            if m:
                return m[0]
    return None


def find_browser(explicit):
    if explicit:
        return explicit
    candidates = [
        r'C:\Program Files\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
        r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
        r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge'):
        p = shutil.which(name)
        if p:
            return p
    return None


def ensure_compiled(javac_bin, jar_path, cls_dir):
    if os.path.isfile(os.path.join(cls_dir, 'LDump.class')) and os.path.isfile(os.path.join(cls_dir, 'PresetDump.class')):
        return
    os.makedirs(cls_dir, exist_ok=True)
    java_files = sorted(glob.glob(os.path.join(JAVA_SRC_DIR, '*.java')))
    print(f'Compiling {len(java_files)} Java tools...', flush=True)
    r = subprocess.run([javac_bin, '--release', '17', '-nowarn', '-d', cls_dir, '-cp', jar_path] + java_files,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        sys.exit('javac failed:\n' + r.stderr.decode('utf-8', 'replace'))


def run_browser_harness(browser, repo_dir, out_dir, seed, areas, check_presets):
    data_files = sorted(f for f in os.listdir(os.path.join(repo_dir, 'data')) if f.endswith('.js'))
    gen_files = ['jhashmap.js', 'necesse-gen.js', 'cave-presets.js', 'cave-chests.js', 'village-gen.js', 'structures.js', 'biome-deco.js']

    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
{''.join(f'<script src="/repo/data/{f}"></script>' for f in data_files)}
{''.join(f'<script src="/repo/js/generator/{f}"></script>' for f in gen_files)}
<script>
(async () => {{
  try {{
    const D = window.NMV_DATA;
    const G = window.NecesseGen;
    G.init(D.constants);
    window.NecesseCave.install(G);
    window.NecesseChests.install(G, D.loot);
    window.NecesseVillage.install(G, D.village, G.Chests);
    G.PresetData = D.presets;
    G.SetData = D.presetSets;
    G.GPData = D.gpData.data;
    G.GPSets = D.gpData.sets;
    G.GPSpec = D.gpData.spec;
    window.NecesseStructures.install(G);
    const V = D.village;
    window.NecesseDeco.install(G, V.objects);
    G.setDecoRules(D.biomeRules);

    const SEED = {json.dumps(seed)};
    const AREAS = {json.dumps(areas)};
    const CHECK_PRESETS = {json.dumps(check_presets)};
    const PRESET_REGIONS = {json.dumps(PRESET_REGIONS)};
    const tileResults = [];
    const presetResults = [];
    let stackCheck = null;

    if (CHECK_PRESETS) {{
      const ref = await (await fetch('/out/reference.json')).json();
      const st = new G.BiomeStack(G.javaStringHash(SEED));
      const pts = ref.points, sd = ref.seeds[SEED];
      const lastV = sd.layers[sd.layers.length - 1].v;
      const lastW = sd.water[sd.water.length - 1].v;
      let biomeBad = 0, waterBad = 0;
      for (let i = 0; i < pts.length; i++) {{
        const [x, y] = pts[i];
        if (st.getExpensiveBiomeID(x, y) !== lastV[i]) biomeBad++;
        if (st.waterValue(x, y) !== lastW[i]) waterBad++;
      }}
      stackCheck = {{ total: pts.length, biomeBad, waterBad }};

      const tailRe = /\\s+(\\d+)\\s+(-?\\d+,-?\\d+)((?:\\s+-?\\d+,-?\\d+,\\d+,\\d+)*)\\s*$/;
      for (const [lv, fn] of [['surface', 'surfacePresetsFull'], ['cave', 'cavePresets'], ['deepcave', 'deepPresets']]) {{
        for (const [px, py] of PRESET_REGIONS) {{
          const txt = await (await fetch(`/out/pd_${{SEED}}_${{lv}}_${{px}}_${{py}}.txt`)).text();
          const game = [];
          let buf = '';
          for (const line of txt.split(/\\r?\\n/)) {{
            if (!line.trim()) continue;
            buf = buf ? (buf + ' ' + line) : line;
            const m = buf.match(tailRe);
            if (m) {{
              game.push({{ id: buf.slice(0, m.index).trim(), idx: +m[1], rects: m[3].trim() ? m[3].trim().split(/\\s+/) : [] }});
              buf = '';
            }}
          }}
          const mine = st.edgeFlags(fn, px, py);
          const gMap = new Map(game.map(g => [g.idx, g]));
          const mMap = new Map(mine.map(p => [p.index, p]));
          let onlyGame = 0, onlyMine = 0, rectDiffs = 0;
          for (const g of game) if (!mMap.has(g.idx)) onlyGame++;
          for (const p of mine) {{
            const g = gMap.get(p.index);
            if (!g) {{ onlyMine++; continue; }}
            const g0 = g.rects[0] || '', m0 = p.rects && p.rects[0] ? p.rects[0].join(',') : '';
            if (g0 && m0 && g0 !== m0) rectDiffs++;
          }}
          presetResults.push({{ lv, px, py, game: game.length, mine: mine.length, onlyGame, onlyMine, rectDiffs }});
        }}
      }}
    }}

    for (const [level, x0, y0] of AREAS) {{
      const w = 128, h = 128;
      const refText = await (await fetch(`/out/${{SEED}}_${{level}}_${{x0}}_${{y0}}.txt`)).text();
      const rows = refText.trim().split(/\\r?\\n/).map(l => l.trim().split(' '));
      const st = new G.BiomeStack(G.javaStringHash(SEED));
      const TN = G.PresetEngine.TN, ON = G.PresetEngine.ON;
      const deep = level === 'deepcave';
      const base = level === 'surface'
        ? (x, y) => st.surfaceBase(x, y)
        : (x, y) => {{ const to = st.caveTileObject(x, y, deep, 1); return [V.tiles[to[0]], V.objects[to[1]]]; }};
      const cache = new Map();
      st._decoCache = {{ [level]: cache }};
      const T = new Array(w * h), O = new Array(w * h), S = new Uint8Array(w * h), SID = new Array(w * h), RECTS = [];
      for (let y = 0; y < h; y++) {{
        for (let x = 0; x < w; x++) {{
          const gx = x0 + x, gy = y0 + y;
          const r = st.decoratedRegion(level, gx >> 4, gy >> 4, base, cache);
          const k = ((gy & 15) << 4) | (gx & 15);
          T[x + y * w] = r.T[k];
          O[x + y * w] = r.O[k];
        }}
      }}
      const fn = level === 'surface' ? 'surfacePresetsFull' : level === 'cave' ? 'cavePresets' : 'deepPresets';
      for (let py = Math.floor((y0 - 64) / 1024); py <= Math.floor((y0 + h + 64) / 1024); py++) {{
        for (let px = Math.floor((x0 - 64) / 1024); px <= Math.floor((x0 + w + 64) / 1024); px++) {{
          for (const p of st.edgeFlags(fn, px, py)) {{
            const q = p.rects[0];
            if (q[0] > x0 + w + 64 || q[1] > y0 + h + 64 || q[0] + q[2] < x0 - 64 || q[1] + q[3] < y0 - 64) continue;
            let L = null;
            try {{
              L = p.id === 'surfacevillages'
                ? st.villageLayout(p)
                : st.structureAt(level, px, py, p.id, q[0], q[1], p.regionTile ? p.index + 1 : 0);
            }} catch (e) {{}}
            if (!L) continue;
            RECTS.push([p.id, L.x0, L.y0, L.n]);
            if (p.id !== 'surfacevillages') {{
              const P = st.packOverlay(L);
              L = {{ x0: P.x0, y0: P.y0, n: P.n, t: Array.from(P.t), o: Array.from(P.o), packed: true }};
            }}
            for (let k = 0; k < L.n * L.n; k++) {{
              const gx = L.x0 + k % L.n - x0, gy = L.y0 + Math.floor(k / L.n) - y0;
              if (gx < 0 || gy < 0 || gx >= w || gy >= h) continue;
              if (L.t[k] !== -2) {{
                T[gx + gy * w] = TN[L.t[k]]; S[gx + gy * w] = 1; SID[gx + gy * w] = p.id;
                if (L.packed && L.o[k] === -2) O[gx + gy * w] = 'air';
              }}
              if (L.o[k] !== -2) {{
                O[gx + gy * w] = ON[L.o[k]]; S[gx + gy * w] = 1; SID[gx + gy * w] = p.id;
              }}
            }}
          }}
        }}
      }}
      let bad = 0;
      const byId = {{}};
      for (let y = 0; y < h; y++) {{
        for (let x = 0; x < w; x++) {{
          const i = x + y * w;
          const [rt, ro] = rows[y][x].split('|');
          if (T[i] !== rt || O[i] !== ro) {{
            bad++;
            const gx = x0 + x, gy = y0 + y;
            const near = SID[i] || (RECTS.find(r => gx >= r[1] - 2 && gy >= r[2] - 2 && gx < r[1] + r[3] + 2 && gy < r[2] + r[3] + 2) || ['-'])[0];
            byId[near] = (byId[near] || 0) + 1;
          }}
        }}
      }}
      tileResults.push({{ area: `${{level}} ${{x0}} ${{y0}}`, bad, total: w * h, pct: +(100 * (1 - bad / (w * h))).toFixed(2), byId }});
    }}
    await fetch('/result', {{ method: 'POST', body: JSON.stringify({{ ok: true, stackCheck, presetResults, tileResults }}) }});
  }} catch (err) {{
    await fetch('/result', {{ method: 'POST', body: JSON.stringify({{ ok: false, error: String(err && err.stack || err) }}) }});
  }}
}})();
</script></body></html>
"""

    done = threading.Event()
    payload = [None]

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def do_GET(self):
            if self.path == '/harness.html':
                b = html.encode('utf-8')
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.end_headers(); self.wfile.write(b)
            elif self.path.startswith('/repo/'):
                p = os.path.join(repo_dir, self.path[6:].replace('/', os.sep))
                with open(p, 'rb') as f:
                    b = f.read()
                self.send_response(200); self.send_header('Content-Type', 'application/javascript; charset=utf-8'); self.end_headers(); self.wfile.write(b)
            elif self.path.startswith('/out/'):
                p = os.path.join(out_dir, self.path[5:])
                with open(p, 'rb') as f:
                    b = f.read()
                self.send_response(200); self.send_header('Content-Type', 'text/plain; charset=utf-8'); self.end_headers(); self.wfile.write(b)
            else:
                self.send_response(404); self.end_headers()

        def do_POST(self):
            n = int(self.headers.get('Content-Length', 0))
            payload[0] = json.loads(self.rfile.read(n).decode('utf-8'))
            self.send_response(200); self.end_headers(); self.wfile.write(b'ok')
            done.set()

    srv = http.server.HTTPServer(('127.0.0.1', 0), Handler)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    profile_dir = tempfile.mkdtemp(prefix='nmv_chrome_')
    proc = subprocess.Popen(
        [browser, '--headless=new', '--disable-gpu', '--no-sandbox', f'--user-data-dir={profile_dir}', f'http://127.0.0.1:{port}/harness.html'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        if not done.wait(timeout=180):
            raise RuntimeError('Timed out waiting for headless browser comparison.')
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        srv.shutdown()
        shutil.rmtree(profile_dir, ignore_errors=True)
    return payload[0]


def main():
    ap = argparse.ArgumentParser(description='Tile-by-tile and PresetDump comparison sweep using headless Chrome/Edge')
    ap.add_argument('seed', nargs='?', default='LS9oW', help='World seed (default: LS9oW)')
    ap.add_argument('--jar', help='Path to Necesse.jar')
    ap.add_argument('--java', help='Path to java binary')
    ap.add_argument('--javac', help='Path to javac binary')
    ap.add_argument('--browser', help='Path to Chrome or Edge binary')
    ap.add_argument('--out', default=os.path.join(HERE, 'out'), help='Cache folder for LDump/PresetDump outputs')
    ap.add_argument('--all-biomes', action='store_true', help='Also test 5 extra areas covering every biome on every layer (for seed LS9oW)')
    ap.add_argument('--presets', action='store_true', help='Also verify 3,000-point BiomeStack and 12 PresetDump regions')
    ap.add_argument('--presets-only', action='store_true', help='Run only BiomeStack + PresetDump checks (skip 128x128 tile dumps)')
    ap.add_argument('--nocache', action='store_true', help='Regenerate cached LDump/PresetDump reference files')
    args = ap.parse_args()

    jar_path = find_jar(args.jar)
    if not jar_path or not os.path.isfile(jar_path):
        sys.exit('Could not find Necesse.jar. Pass --jar /path/to/Necesse.jar or set NECESSE_JAR.')
    java_bin = find_java(jar_path, args.java)
    javac_bin = find_javac(args.javac)
    browser = find_browser(args.browser)
    if not java_bin or not javac_bin:
        sys.exit(f'Need java ({java_bin}) and javac ({javac_bin}).')
    if not browser:
        sys.exit('Could not find Chrome or Edge. Pass --browser /path/to/chrome.')

    out_dir = os.path.abspath(args.out)
    cls_dir = os.path.join(out_dir, 'classes')
    run_dir = os.path.join(out_dir, 'run')
    port_dir = os.path.join(out_dir, 'port')
    for d in (out_dir, cls_dir, run_dir, port_dir):
        os.makedirs(d, exist_ok=True)

    ensure_compiled(javac_bin, jar_path, cls_dir)
    cp = cls_dir + os.pathsep + jar_path

    check_presets = args.presets or args.presets_only
    areas = [] if args.presets_only else (DEFAULT_AREAS + (EXTRA_BIOME_AREAS if args.all_biomes else []))

    if check_presets:
        ref_json = os.path.join(out_dir, 'reference.json')
        if args.nocache or not os.path.isfile(ref_json):
            print('Generating BiomeStack reference.json...', flush=True)
            r = subprocess.run([java_bin, '-cp', cp, 'Dump', args.seed], cwd=run_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if r.returncode != 0:
                sys.exit(f'Dump failed (exit {r.returncode})')
            shutil.copyfile(os.path.join(port_dir, 'reference.json'), ref_json)
        for lv in ('surface', 'cave', 'deepcave'):
            for px, py in PRESET_REGIONS:
                pf = os.path.join(out_dir, f'pd_{args.seed}_{lv}_{px}_{py}.txt')
                if args.nocache or not os.path.isfile(pf) or os.path.getsize(pf) == 0:
                    print(f'PresetDump {lv} ({px},{py})...', flush=True)
                    r = subprocess.run([java_bin, '-cp', cp, 'PresetDump', args.seed, lv, str(px), str(py), pf],
                                       cwd=run_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    if r.returncode != 0:
                        sys.exit(f'PresetDump failed on {lv} ({px},{py})')

    for lv, x0, y0 in areas:
        rf = os.path.join(out_dir, f'{args.seed}_{lv}_{x0}_{y0}.txt')
        if args.nocache or not os.path.isfile(rf) or os.path.getsize(rf) == 0:
            print(f'LDump {lv} {x0} {y0}...', flush=True)
            r = subprocess.run([java_bin, '-cp', cp, 'LDump', args.seed, lv, str(x0), str(y0), '128', '128', rf],
                               cwd=run_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if r.returncode != 0:
                sys.exit(f'LDump failed on {lv} {x0} {y0}')

    print('Running viewer generator in headless browser...', flush=True)
    res = run_browser_harness(browser, REPO_DIR, out_dir, args.seed, areas, check_presets)
    if not res.get('ok'):
        sys.exit('Browser harness error:\n' + res.get('error', 'unknown'))

    failed = False
    if res.get('stackCheck'):
        sc = res['stackCheck']
        print(f'\n=== BiomeGeneratorStack ({sc["total"]} points) ===')
        print(f'  expensiveBiomeID mismatches: {sc["biomeBad"]}')
        print(f'  waterValue mismatches      : {sc["waterBad"]}')
        if sc['biomeBad'] or sc['waterBad']:
            failed = True

    if res.get('presetResults'):
        print('\n=== PresetDump (12 x 1024x1024 regions) ===')
        for pr in res['presetResults']:
            ok = pr['onlyGame'] == 0 and pr['onlyMine'] == 0 and pr['rectDiffs'] == 0
            if not ok:
                failed = True
            print(f'  {pr["lv"]:8s} ({pr["px"]:2d},{pr["py"]:2d})  game={pr["game"]:4d} mine={pr["mine"]:4d}  rectDiffs={pr["rectDiffs"]} onlyGame={pr["onlyGame"]} onlyMine={pr["onlyMine"]}')

    if res.get('tileResults'):
        print('\n=== Tile-by-tile comparison (128x128 areas) ===')
        for tr in res['tileResults']:
            if tr['pct'] < 99.4:
                failed = True
            print(f'  {tr["area"]:22s} mismatch {tr["bad"]:4d} / {tr["total"]} ({tr["pct"]:6.2f}% match)  byId={json.dumps(tr["byId"])}')

    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
