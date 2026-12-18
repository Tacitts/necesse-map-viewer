// Compare the viewer's structure placement against PresetDump output from the game.
//   node preset_compare.js <seed> <surface|cave|deepcave> <px> <py> <presetdump.txt>
// presetdump.txt comes from PresetDump.java (see ../README.md).
// Catches structure count, bounding box, and index-shift bugs across a whole 1024x1024 preset region.
const path = require('path'), vm = require('vm'), fs = require('fs');
const REPO = path.resolve(__dirname, '../../..');
global.window = global;
for (const f of fs.readdirSync(path.join(REPO, 'data'))) {
  vm.runInThisContext(fs.readFileSync(path.join(REPO, 'data', f), 'utf8'), { filename: f });
}
const D = global.NMV_DATA, GEN = p => require(path.join(REPO, 'js/generator', p));
const G = GEN('necesse-gen.js'); G.init(D.constants); GEN('cave-presets.js').install(G);
GEN('cave-chests.js').install(G, D.loot); GEN('village-gen.js').install(G, D.village, G.Chests);
G.PresetData = D.presets; G.SetData = D.presetSets; G.GPData = D.gpData.data; G.GPSets = D.gpData.sets; G.GPSpec = D.gpData.spec;
GEN('structures.js').install(G);

const [seed, level, PX, PY, ref] = process.argv.slice(2);
if (!ref) {
  console.error('Usage: node preset_compare.js <seed> <surface|cave|deepcave> <px> <py> <presetdump.txt>');
  process.exit(2);
}
const px = +PX, py = +PY;
const fn = level === 'surface' ? 'surfacePresetsFull' : level === 'cave' ? 'cavePresets' : 'deepPresets';
const st = new G.BiomeStack(G.javaStringHash(seed));
const mine = st.edgeFlags(fn, px, py);

// PresetDump lines can wrap when getDebugName() contains a newline, and some debug names have spaces.
// Every record ends with: `<index> <regX>,<regY>[ x,y,w,h...]`
const rawLines = fs.readFileSync(ref, 'utf8').split(/\r?\n/);
const game = [];
let buf = '';
const tailRe = /\s+(\d+)\s+(-?\d+,-?\d+)((?:\s+-?\d+,-?\d+,\d+,\d+)*)\s*$/;
for (const line of rawLines) {
  if (!line.trim()) continue;
  buf = buf ? (buf + ' ' + line) : line;
  const m = buf.match(tailRe);
  if (m) {
    const id = buf.slice(0, m.index).trim();
    const rects = m[3].trim() ? m[3].trim().split(/\s+/) : [];
    game.push({ id, idx: +m[1], reg: m[2], rects });
    buf = '';
  }
}

const gMap = new Map(game.map(g => [g.idx, g]));
const mMap = new Map(mine.map(p => [p.index, p]));
const onlyGame = game.filter(g => !mMap.has(g.idx));
const onlyMine = mine.filter(p => !gMap.has(p.index));
const rectDiffs = [];
for (const p of mine) {
  const g = gMap.get(p.index);
  if (!g) continue;
  const g0 = g.rects[0] || '';
  const m0 = p.rects && p.rects[0] ? p.rects[0].join(',') : '';
  if (g0 && m0 && g0 !== m0) rectDiffs.push({ idx: p.index, mine: `${p.id} ${m0}`, game: `${g.id} ${g0}` });
}

console.log(`${level} (${px},${py})  game=${game.length} mine=${mine.length}  rectDiffs=${rectDiffs.length} onlyGame=${onlyGame.length} onlyMine=${onlyMine.length}`);
const limit = +(process.env.N || 10);
if (onlyGame.length) console.log('  onlyGame :', onlyGame.slice(0, limit));
if (onlyMine.length) console.log('  onlyMine :', onlyMine.slice(0, limit).map(p => ({ id: p.id, idx: p.index, rect0: p.rects && p.rects[0] })));
if (rectDiffs.length) console.log('  rectDiffs:', rectDiffs.slice(0, limit));
process.exit(onlyGame.length || onlyMine.length || rectDiffs.length ? 1 : 0);
