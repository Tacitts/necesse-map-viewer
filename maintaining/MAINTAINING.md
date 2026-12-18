# Maintaining the Necesse Map Viewer

These are notes for whoever works on this project next, a person or an AI assistant. They cover what the project is, how it is put together, how to change it safely, and how to update it for a new Necesse version. Read this file first, then the main README in the repo root, then [tools/README.md](tools/README.md).

## The short version

- **What it is:** a static website. Players open their Necesse world save (`.zip`) in the browser. The viewer draws the saved map, then fills in the areas they haven't explored by running a JavaScript port of the game's own world generator on the world's seed. It also shows structures and chests, with their loot.
- **Where it runs:** GitHub Pages, from the `main` branch of this repo, at https://tacitts.github.io/necesse-map-viewer/. A push to `main` deploys it, usually within a minute or two. There is no build step on GitHub. The files in the repo are exactly what is served.
- **The front page:** https://tacitts.github.io/ is a separate repo, `Tacitts/tacitts.github.io`. It has one `index.html` and some images. It says which game version the viewer supports, so update it when the version changes.
- **The viewer has no server.** Saves are read in the browser and never uploaded.
- **Game version:** the generator follows **Necesse 1.4.1** ("Worlds Refined" + 1.4.1 of December 2026, which changed nothing the viewer uses in world generation, registries, presets, or loot). From 1.4 on, the game generates unexplored areas of every world the 1.4 way, old worlds included. So the viewer has a single generator and no version switch.

## The owner's ground rules

1. **Don't push until the owner says "push".** Make and commit changes locally, show the result, and wait. Automated reminders to push don't count as permission.
2. **Credit the owner on every commit** with this trailer:
   ```
   Co-authored-by: Tacitts <85731039+Tacitts@users.noreply.github.com>
   ```
3. **Keep `google746ed00912aa0382.html`.** Google Search Console uses it to confirm the site belongs to the owner.
4. **Keep the GoatCounter script** in `index.html` (`tacitts.goatcounter.com`). It is the visit counter, and it collects no personal data.
5. The viewer has no offline download and no GitHub release, because the website is how people use it.
6. Write any text players will read in plain, friendly English.

## How the files fit together

`index.html` loads, in this order:

1. `data/*.js`: game data. Each file sets one entry on a global, `window.NMV_DATA.<name>`. Every file has one top-level key per line so it can be read on GitHub.
2. `js/generator/*.js`: the generator modules. Each one wraps itself in `(function (root) { ... })(typeof self !== 'undefined' ? self : this)` and puts its API on the global object (`NecesseGen`, ...). The same files also run in Node, which is how the generator is tested. See *Checking your work* below.
3. `js/viewer.js`: the viewer. It reads the save, draws the map, and runs the panels, search and hover cards. It starts background Web Workers that load the generator files with `importScripts()`. That is why the site has to be served over HTTP and won't work when opened as a local file.

To try it locally, run `python3 -m http.server` in the repo folder, open http://localhost:8000/ and choose a world `.zip`.

### What each generator file does

| File | Its job |
|---|---|
| `necesse-gen.js` | The biome generator: a port of the game's `BiomeGeneratorStack` and its layers. It produces biomes, ocean, rivers, beaches, cave and deep cave terrain, the 1.4 surface rock formations (`surfaceRock`, `surfaceBase`), and the game's Java random number generator. |
| `cave-presets.js` | Where each structure goes on every layer, with the same random draws the game uses. Each structure is a "preset" in a 1024x1024-tile "preset region". |
| `cave-chests.js` | Loot tables, and the random generator for each structure: `placeRandom(seed, p)` = `GameRandom(seed).nextSeeded(regionX).nextSeeded(regionY).nextSeeded(indexInRegion)`. |
| `village-gen.js` | Villages, and the preset engine that the other structures use too (rotating, mirroring and swapping materials). |
| `structures.js` | Builds every other structure tile by tile. `GP_EXTRA.<Name>` holds the extra steps some structures run after they are built (random wear, swapped objects and so on). |
| `biome-deco.js` | Biome decoration: trees, grass, flowers, rocks, ores and cave plants, following `data/biomeRules.js`. |
| `jhashmap.js` | Java `HashMap` iteration order. The game loops over hash maps in places, so the order matters. |

### Data files

| File | What it holds | Where it comes from in the game |
|---|---|---|
| `constants.js` | Noise tables, biome tickets, the generator's colour palettes and tile lists | Biome classes and the world generator |
| `biomeRules.js` | What each biome places, with chances and tests | Decompiled `*Biome` classes, `generateRegion...` methods |
| `presets.js` | Tiles and objects of the game's fixed structure pieces | The preset classes' scripts |
| `presetSets.js` | Material sets: walls, floors, furniture, trees, hedges, carpets and so on | `necesse.level.maps.presets.set.*` |
| `gpData.js` | Surface and cave "generation presets" (chapels, homesteads, fountains and so on), their placement rules and set lists | The `*GenerationPreset` classes |
| `village.js` | Village pieces, plus tile and object names and flags | Village preset classes and registries |
| `loot.js` | The loot tables the viewer uses | `LootTablePresets` and others |
| `saveColors.js` | Map colour of every tile and object, by name | The game's map colours |
| `names.js` | Display names | Built from string IDs |
| `items.js` + `images/items.png` | Item icon atlas | Textures in the game's `res.data` |
| `icons.js` | Structure icons on the map | Made for the viewer |

**The ID gotcha.** The game gives every tile and object a number (registry ID), and those numbers move between versions. 1.4 added items in the middle of the lists. Inside the generator, the viewer keeps the **1.3.3 numbering**. Any data exported from a newer game must be **remapped by name** into that numbering. Saves store names, so they aren't affected. When you add a new tile or object, put it in the name tables. Don't assume the game's current number.

## Making ordinary changes

For interface work, styles, wording and bug fixes, edit the files here directly. Then test locally, commit with the trailer, and wait for "push".

## Updating for a new Necesse version

The aim is that unexplored areas in the viewer match what the game itself generates. This is the workflow used for the 1.4 update.

1. **Get the new game files.** They are in the Steam folder: `C:\Program Files (x86)\Steam\steamapps\common\Necesse\Necesse.jar` (the code) and `res.data` (textures, needed only for icons).
2. **Run a quick automated data check first.** Even without an old copy of `Necesse.jar`, run:
   ```
   python3 maintaining/tools/scripts/version_check.py
   ```
   It compiles and runs the Java exporters against your installed `Necesse.jar` and diffs tiles, objects, map colours, items, noise/biome constants, generation presets, material sets, and loot tables directly against `data/*.js`. For minor patches, this tells you in ~30 seconds whether any data changed at all. Follow it with `sweep_browser.py --presets --all-biomes --nocache` (or `sweep.sh`) to verify world generation itself didn't change.
3. **Find what changed in code (if anything did).** `tools/scripts/jardiff.py old.jar new.jar` lists the changed and added classes. Decompile only those with `tools/scripts/jdec.py` (or CFR) and diff old against new. The packages that matter are:
   - `necesse/engine/world/**`: the generator, biome generator layers, world presets, `WorldEntity`, `SpawnTileFinder`;
   - `necesse/level/maps/biomes/**`: biome decoration rules;
   - `necesse/level/maps/presets/**`, including `set/`: structures and material sets;
   - `necesse/level/gameTile/*` and `gameObject/*`: placement checks such as `isValid`, `canPlace` and `tickValid`;
   - `necesse/engine/registries/*`: new tiles, objects and items, which shift IDs;
   - `necesse/inventory/lootTable/**`: loot.

   Changes elsewhere, such as mobs, UI or networking, don't affect the map. Read the patch notes too, but trust the code over them.
4. **Port the changes** into `js/generator/*`, keeping the game's order of random draws. Most bugs come from drawing random numbers in a different order, or a different number of times, than the game does.
5. **Re-export changed data** with the Java exporters in `tools/java/`. They read the game's own registries and classes and write JSON: the registry name lists, map colours, item list, loot tables, preset sets and generation preset set lists. Remap IDs by name (`remap_sets.py`), then write `data/*.js` with `tools/scripts/make_data_js.py`. Biome rules come from the decompiled biome classes (`make_biome_rules.py`).
6. **New item icons** come from `res.data`. `tools/java/ResDump.java` uses the game's own reader to write every texture out as PNG, and `tools/scripts/build_item_icons.py` builds the atlas. Item textures are under `items/`. Some items only have a mob icon (`mobs/icons/`), a logic gate texture (`logic/`), or a held or worn sprite sheet (`player/holditems/`, `player/armor/`). Add new icons to the `images/items.png` atlas and to `data/items.js`.
7. **Check it against the real game** (next section).
8. Update the version wording in the README, in the viewer's top bar ("Updated for Necesse 1.4.1", in `index.html`), in the page description meta tags, in this file, and on the front page in `Tacitts/tacitts.github.io`.

## Checking your work

Compare tile by tile against the game's own generator:

- **Reference:** `tools/java/LDump.java`, run with the new `Necesse.jar`, generates a world from a seed without opening the game. It dumps a rectangle of one layer as text, one line per row, with entries like `tilename|objectname`.
- **The port:** `tools/compare/compare.js` loads the repo's own generator and data files in Node, builds the same rectangle, and lists every tile that differs. `tools/compare/sweep.sh` does both steps for a set of test areas (pass `ALL_BIOMES=1` to include 5 extra areas covering every biome on every layer). On Windows without Node or WSL, `tools/compare/sweep_browser.py` runs the same sweep in headless Chrome/Edge using Python 3.
- **Structure placement check:** `tools/compare/preset_compare.js` (or `sweep_browser.py --presets`) compares `PresetDump` across whole `1024x1024` preset regions (thousands of structures per check) plus 3,000 `BiomeGeneratorStack` sample points. Run this alongside tile dumps — it catches rare boundary or index-shift bugs that a few 128x128 tile windows can miss.
- **Areas to test:** several 128x128 areas on the surface, cave and deep cave, including some with villages and structures, covering all 5 biomes on all 3 layers. The test world used for 1.4/1.4.1 is seed `LS9oW`.
- **Target:** 99.5% or better on every area. 1.4 ended at 99.5–100% on the surface, 99.96–99.99% in caves and 99.99–100% in the deep cave.
- **Differences you can't fix:** grass and trees on the edges of the game's 16x16 regions. Which side keeps a tree depends on which region was generated first, and in the real game that follows the order the player explores. Don't chase these.
- **Also check** that both a current world and an old 1.3.3 world load in the browser without console errors, and that the legend and lists look right.

## Lessons from past updates

- **A structure index shift changes every later random draw.** In 1.4, charred forests stopped adding one big preset for the whole forest. Every structure after one in the same preset region then got the next-lower index, and so different random furniture, trees and doors. When several structures of different kinds go wrong in the same way, look for a change in what was added to the region before them.
- **Some structures run extra random steps** after they are built: wear and tear, randomly kept objects, swapped doors. They are easy to miss because the preset class doesn't change. Look for a structure's random use in both its preset class and its `*GenerationPreset.getPreset()`.
- **Water touching lava turns to rock** during generation, through `tickValid`. This applies to `watertile` and `spiritwatertile`.
- **`PresetSet.replaceWith(..., false)`** swaps a structure's objects but keeps its tiles. 1.4 uses it for large temple ruins.
- **A stale minified data file** once kept a fix from reaching the site. Check the data that is actually served.
- **The game's random number generator is Java's `java.util.Random`.** `GameRandom.nextSeeded(x)` builds a new generator from `nextLong()` and `x`. `getChance(float)` and `getChance(double)` round differently, so match the type the game uses.
- **`WorldPresetsRegion.endTileX` / `endTileY` are inclusive (`start + 1023`).** `WorldPreset.findRandomPresetTileFromRegion` uses `start + 1024 - w` as the upper bound for `getIntBetween`, so it can pick a tile where `x + w === start + 1024`, which `WorldPresetTester.canApply` then rejects (`x + w > endTileX`). Keep `1024 - w` in `gpTileFromRegion` (to preserve the exact RNG draw) and `>=` in `gpCanApply`.
- **Ignore JVM `HashSet` order diffs in `GPSets` and `LootExport`.** Arrays built from Java `HashSet`s (like `FurnitureSet` / `FloorSet` lists in `GPSets` and `enchants` lists in `LootExport`) change order across JVMs and OSes even on the exact same `Necesse.jar`. Compare them as sets before assuming the game changed.
- **Working on Windows without WSL or Node.js:** Necesse ships with its own Java 17 runtime (`Necesse\jre\bin\java.exe`). If you compile the tools with a newer `javac` (e.g. a JDK 21/25 or JetBrains JBR), pass `--release 17` so the classes run on Necesse's JRE, and use `;` instead of `:` in `-cp`. Both `version_check.py` and `sweep_browser.py` handle this automatically.

## The tools

The tools for all of this are in [`tools/`](tools/README.md), next to this file:

- **Comparing:** `compare/sweep.sh` and `compare.js` check the viewer against the game.
- **Reading the game:** the Java reference dump and data exporters.
- **The rest:** the jar diff, the decompiler and the data conversion scripts.

Each tool runs against your own `Necesse.jar`. The website doesn't use any of them.
