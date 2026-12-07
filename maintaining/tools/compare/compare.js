// Compare the viewer's generator with the game's own, tile by tile.
//   node compare.js <seed> <surface|cave|deepcave> <x> <y> <w> <h> <reference.txt>
// reference.txt comes from the LDump Java program (see ../README.md): one line per row, "tile|object" per tile.
// Options (environment variables):
//   VIEWER=1   build structures exactly as the viewer draws them (recommended)
//   N=40       how many kinds of mismatch to list (default 20)
//   LIST=1     print every mismatching tile: D x y structure mine -> game
//   MAP=1      print a map of the area (. ground, , structure, x/S mismatch)
//   SHOWID=id  draw each structure with that id side by side, mine | game
//   BOX=x,y,w,h  print the objects of a box, mine | game
const path = require('path'), vm = require('vm'), fsx = require('fs');
const REPO = path.resolve(__dirname, '../../..');
global.window = global;
for (const f of fsx.readdirSync(path.join(REPO, 'data'))) vm.runInThisContext(fsx.readFileSync(path.join(REPO, 'data', f), 'utf8'), { filename: f });
const D = global.NMV_DATA, GEN = p => require(path.join(REPO, 'js/generator', p));
const G = GEN('necesse-gen.js'); G.init(D.constants); GEN('cave-presets.js').install(G);
GEN('cave-chests.js').install(G, D.loot); GEN('village-gen.js').install(G, D.village, G.Chests);
G.PresetData = D.presets; G.SetData = D.presetSets; G.GPData = D.gpData.data; G.GPSets = D.gpData.sets; G.GPSpec = D.gpData.spec; GEN('structures.js').install(G);
const V = D.village; GEN('biome-deco.js').install(G, V.objects); G.setDecoRules(D.biomeRules);
const fs = require('fs');
const [seed, level, X, Y, W, H, ref] = process.argv.slice(2); const x0 = +X, y0 = +Y, w = +W, h = +H;
const st = new G.BiomeStack(G.javaStringHash(seed)); const TN = G.PresetEngine.TN, ON = G.PresetEngine.ON;
const deep = level === 'deepcave';
const base = level === 'surface' ? (x, y) => st.surfaceBase(x, y) : (x, y) => { const to = st.caveTileObject(x, y, deep, 1); return [V.tiles[to[0]], V.objects[to[1]]]; };
const cache = new Map(); if (process.env.VIEWER) st._decoCache = { [level]: cache }; const T = [], O = [], S = new Uint8Array(w * h), SID = [], RECTS = [];
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const gx = x0 + x, gy = y0 + y, r = st.decoratedRegion(level, gx >> 4, gy >> 4, base, cache), k = ((gy & 15) << 4) | (gx & 15); T[x + y * w] = r.T[k]; O[x + y * w] = r.O[k]; }
const fn = level === 'surface' ? 'surfacePresetsFull' : level === 'cave' ? 'cavePresets' : 'deepPresets';
for (let py = Math.floor((y0 - 64) / 1024); py <= Math.floor((y0 + h + 64) / 1024); py++) for (let px = Math.floor((x0 - 64) / 1024); px <= Math.floor((x0 + w + 64) / 1024); px++) {
  for (const p of st.edgeFlags(fn, px, py)) {
    const q = p.rects[0]; if (q[0] > x0 + w + 64 || q[1] > y0 + h + 64 || q[0] + q[2] < x0 - 64 || q[1] + q[3] < y0 - 64) continue;
    let L = null;
    try { L = p.id === 'surfacevillages' ? st.villageLayout(p) : st.structureAt(level, px, py, p.id, q[0], q[1], p.regionTile ? p.index + 1 : 0); } catch (e) {}
    if (!L) continue; RECTS.push([p.id, L.x0, L.y0, L.n]);
    if (process.env.VIEWER && p.id !== 'surfacevillages') { const P = st.packOverlay(L); L = { x0: P.x0, y0: P.y0, n: P.n, t: Array.from(P.t), o: Array.from(P.o), packed: true }; }
    for (let k = 0; k < L.n * L.n; k++) { const gx = L.x0 + k % L.n - x0, gy = L.y0 + Math.floor(k / L.n) - y0; if (gx < 0 || gy < 0 || gx >= w || gy >= h) continue;
      if (L.t[k] !== -2) { T[gx + gy * w] = TN[L.t[k]]; S[gx + gy * w] = 1; SID[gx + gy * w] = p.id; if (L.packed && L.o[k] === -2) O[gx + gy * w] = 'air'; } if (L.o[k] !== -2) { O[gx + gy * w] = ON[L.o[k]]; S[gx + gy * w] = 1; SID[gx + gy * w] = p.id; } }
  } }
const rows = fs.readFileSync(ref, 'utf8').trim().split('\n').map(l => l.split(' '));
let bad = 0, cat = {}, map = [], byId = {};
for (let y = 0; y < h; y++) { let s = ''; for (let x = 0; x < w; x++) { const i = x + y * w, [rt, ro] = rows[y][x].split('|');
  const ok = T[i] === rt && O[i] === ro; if (!ok) { bad++; const gx = x0 + x, gy = y0 + y; const near = SID[i] || (RECTS.find(r => gx >= r[1] - 2 && gy >= r[2] - 2 && gx < r[1] + r[3] + 2 && gy < r[2] + r[3] + 2) || ['-'])[0]; byId[near] = (byId[near] || 0) + 1; const k = (S[i] ? 'S ' : '  ') + T[i] + '|' + O[i] + ' -> ' + rt + '|' + ro; cat[k] = (cat[k] || 0) + 1; }
  s += ok ? (S[i] ? ',' : '.') : (S[i] ? 'S' : 'x'); } map.push(s); }
console.log('mismatch', bad, '/', w * h, (100 * (1 - bad / (w * h))).toFixed(2) + '% match');
console.log('by structure', JSON.stringify(byId));
console.log(Object.entries(cat).sort((a, b) => b[1] - a[1]).slice(0, +(process.env.N || 20)));
if (process.env.MAP) map.forEach((r, i) => console.log(String(y0 + i).padStart(5) + ' ' + r));
if (process.env.SHOWID) {
  for (const r of RECTS.filter(r => r[0] === process.env.SHOWID)) {
    let n = 0; const lines = [];
    for (let y = r[2] - 1; y < r[2] + r[3] + 1; y++) { let a = '', b = ''; for (let x = r[1] - 1; x < r[1] + r[3] + 1; x++) { const xx = x - x0, yy = y - y0; if (xx < 0 || yy < 0 || xx >= w || yy >= h) { a += ' '; b += ' '; continue; } const i = xx + yy * w, [rt, ro] = rows[yy][xx].split('|');
      const c = (t, o) => o === 'air' ? (t === 'woodfloor' ? 'f' : '.') : /wall/.test(o) ? '#' : /rock/.test(o) ? 'r' : /chest|crate|vase/.test(o) ? 'c' : 'o';
      a += c(T[i], O[i]); b += c(rt, ro); if (T[i] !== rt || O[i] !== ro) n++; } lines.push(a + '   ' + b); }
    if (n) { console.log(r, 'mismatches', n, '  mine | game'); lines.forEach(l => console.log('  ' + l)); }
  }
}
if (process.env.BOX) { const [bx, by, bw, bh] = process.env.BOX.split(',').map(Number); const ab = {}; let n = 0;
  const ch = s => { if (s === 'air') return '.'; if (!ab[s]) ab[s] = String.fromCharCode(65 + n++ % 26) + (n > 26 ? "'" : ''); return ab[s][0]; };
  for (let y = by; y < by + bh; y++) { let a = '', b = ''; for (let x = bx; x < bx + bw; x++) { const i = (x - x0) + (y - y0) * w; const [rt, ro] = rows[y - y0][x - x0].split('|'); a += ch(O[i]); b += ch(ro); } console.log(String(y).padStart(5), a, ' | ', b); }
  console.log(ab); }
if (process.env.LIST) { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = x + y * w, [rt, ro] = rows[y][x].split('|'); if (T[i] !== rt || O[i] !== ro) { const gx = x0 + x, gy = y0 + y; console.log('D', gx, gy, SID[i] || '-', T[i] + '|' + O[i], '->', rt + '|' + ro); } } }
