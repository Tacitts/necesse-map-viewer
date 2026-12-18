# Development tools

These are the tools used to update the viewer for new Necesse versions and to check it against the game. The website doesn't use any of them. They don't contain the game either: every Java tool runs against **your own** `Necesse.jar`, from the Steam folder `C:\Program Files (x86)\Steam\steamapps\common\Necesse`.

They grew while the viewer was being built, so some are rough. The ones you'll use most often are the quick data checker (`scripts/version_check.py`), the comparison tools (`compare/`), and the jar diff (`scripts/jardiff.py`). They were tested against Necesse 1.4 and 1.4.1.

You need Java 17 or newer (`javac` and `java` — Necesse ships its own Java 17 JRE under `Necesse/jre/bin/`), Python 3 (Pillow only for icons), and either Node.js (`sweep.sh` / `compare.js` / `preset_compare.js`) or Chrome/Edge (`sweep_browser.py`).

## Folders

| Folder | What is in it |
|---|---|
| `compare/` | Checks the viewer against the game, tile by tile. Start here. |
| `java/` | Programs that run the game's own code: the reference map dump, and the data exporters. |
| `scripts/` | Python helpers: jar diff, decompiler, converting data into the repo's `data/*.js`, icons, save reading. |

## Quick check after a game update

```
python3 scripts/version_check.py
```

Auto-detects your Steam `Necesse.jar` (or pass `--jar /path/to/Necesse.jar`), compiles and runs the Java exporters, and diffs tiles, objects, map colours, items, constants, generation presets, material sets and loot tables against `data/*.js`. It ignores JVM `HashSet` ordering noise in `GPSets` and remaps `PresetSet` IDs by name.

## Checking the viewer against the game

**With Node.js + bash:**
```
NECESSE_JAR=/path/to/Necesse.jar bash compare/sweep.sh LS9oW
# Or cover all 5 biomes on all 3 layers (16 areas):
ALL_BIOMES=1 NECESSE_JAR=/path/to/Necesse.jar bash compare/sweep.sh LS9oW
```

**On Windows (or anywhere without Node.js / bash), using headless Chrome or Edge:**
```
python3 compare/sweep_browser.py LS9oW --presets --all-biomes
```
Pass `--nocache` after a game update so cached dumps in `compare/out/` are rebuilt against the new `Necesse.jar`. `--presets` also checks 3,000 `BiomeGeneratorStack` sample points and 12 whole `1024x1024` preset regions (`PresetDump`) across all three layers.

To compare a single `PresetDump` region in Node:
```
node compare/preset_compare.js LS9oW surface -1 0 compare/out/pd_LS9oW_surface_-1_0.txt
```

This compiles the Java tools and uses `LDump` to make reference dumps of 11 test areas (16 with `ALL_BIOMES=1` / `--all-biomes`) with the game's own generator. Dumps are cached in `compare/out/`; delete them (or pass `--nocache`) after a game update. It then runs the viewer's generator on each area and prints the match. On 1.4 / 1.4.1 the result is 99.5–100% on the surface, 99.93–99.99% in caves, and 99.97–100% underground.

To look into one area:

```
VIEWER=1 LIST=1 node compare/compare.js LS9oW surface 1200 -900 128 128 compare/out/LS9oW_surface_1200_-900.txt
```

`LIST=1` prints every tile that differs (`D x y structure mine -> game`). The top of `compare.js` lists the other options. `MAP=1` prints a map of the area, `SHOWID=gp:AbandonedFountain` draws one structure side by side with the game's, and `BOX=x,y,w,h` prints a box of objects.

`compare.js` loads the generator and data straight from the repo (`js/generator/`, `data/`), so it always tests what the website serves.

## Finding what changed in a new version

```
python3 scripts/jardiff.py old/Necesse.jar new/Necesse.jar
```

This lists the classes that were changed, added or removed. Decompile the ones that matter (MAINTAINING.md lists the packages) with:

```
python3 scripts/jdec.py old/Necesse.jar necesse/level/maps/presets/ElderHousePreset > old.txt
python3 scripts/jdec.py new/Necesse.jar necesse/level/maps/presets/ElderHousePreset > new.txt
diff old.txt new.txt
```

`jdec.py` turns `javap -c -p` output into rough Java with `goto`s. It's ugly but complete, and good for diffing. Numbered lambdas (`lambda$new$3`) often get renumbered between versions, so ignore those lines. If you have a real decompiler, such as CFR or Vineflower, it's easier to read.

## Exporting game data

Run the Java exporters from a scratch "work" folder. Make a `run/` folder inside it, with a `port/` folder next to `run/`; some tools write to `../port/`. Compile once:

```
javac --release 17 -nowarn -d classes -cp /path/to/Necesse.jar /path/to/repo/maintaining/tools/java/*.java
java -cp classes:/path/to/Necesse.jar <Tool> <args>    # use ';' instead of ':' on Windows
```

All of them start the game headless through `NecesseMapGen.initGame()`, with no window and no mods.

| Tool | Writes | Used for |
|---|---|---|
| `LDump seed level x y w h out.txt` | `tile\|object` for each tile of an area, as the game generates it | The reference for `compare/` |
| `RegIds > ids.txt` | `O <id> <name>` / `T <id> <name>` for every object and tile | Remapping IDs between versions (`remap_sets.py`) |
| `ColorTable` | `../port/colortable.json` | `data/saveColors.js` |
| `ItemList` | `items.tsv`: string ID, class, rarity and more | Item names and icons |
| `LootExport` | `loot.json` | `data/loot.js`. Keep only the tables the viewer uses; see `lootdata.min.json` in the current data |
| `SetExport2 out.json` | Every preset material set (walls, floors, furniture, ...) | `data/presetSets.js`, after `remap_sets.py` |
| `GPDump out.json`, `GPSets out.json` | Generation presets with their placement rules and set lists | `data/gpData.js` (`data` and `sets`) |
| `VExport <arg> out.json` | Village pieces and object flags | `data/village.js` |
| `Dump` | `../port/constants.json` and a reference file | `data/constants.js` (noise tables, biome tickets) |
| `PresetDump seed level ... out` | The structures the game places in an area | Checking structure placement |
| `DecoFlags`, `DecoFlags2`, `ObjInfo` | Object and tile flags (stdout) | Inputs to `make_biome_rules.py` |
| `OresExport`, `RuinsExport` | `ores.json`, `ruins.json` | Ore veins and cave ruins |
| `ResDump res.data outdir` | Every texture in the game's `res.data`, as PNG | Item icons |

Then:

- `scripts/make_biome_rules.py` builds `port/biomerules.json` from the decompiled biome classes (`jdec.py` output of each `*Biome` class, saved as `v14/dec/bi/<Name>Biome.txt`) and the flag files above.
- `scripts/make_gp_spec.py` builds `port/gpspec.json`, the order in which each generation preset draws its random materials, from decompiled `*GenerationPreset` and preset classes.
- `scripts/remap_sets.py` remaps newly exported sets into the viewer's ID numbering (see "The ID gotcha" in MAINTAINING.md).
- `scripts/build_item_icons.py` builds `port/items.json` with the icon atlas, from `items.tsv`, the `ResDump` textures and `colortable.json`. Names are split into words with `names.py`, which needs the `hunspell` English dictionary at `/usr/share/hunspell/en_US.dic`.
- `scripts/make_data_js.py <repo>` writes `data/*.js` (and `images/items.png`) from the JSON in `port/`.

The Python scripts read and write inside the work folder: set `NMV_WORK=/path/to/work`, or run them from it. Each one opens with the files it expects, so read that before you run it.

## Reading saves

- `scripts/save_dump.py <unzipped save> surface` dumps the saved tiles of a layer.
- `scripts/compare_save.py` compares that dump with an `LDump` reference. This is how you confirm `LDump` matches a real world: the only differences should be grass and trees that grew after the area was made.
