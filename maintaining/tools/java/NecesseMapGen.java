import necesse.engine.util.LevelIdentifier;
import necesse.engine.world.WorldEntity;
import necesse.level.maps.CaveLevel;
import necesse.level.maps.DeepCaveLevel;
import necesse.level.maps.Level;
import necesse.level.maps.SurfaceLevel;
import necesse.level.maps.regionSystem.Region;

import java.awt.Color;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;
import java.util.zip.*;

/**
 * Generates Necesse map images (.mapdata files, the same format the game writes for explored areas)
 * for any area of a world, by running the game's own world generator from Necesse.jar.
 *
 * Run from the Necesse install folder (Windows uses ; between classpath entries, macOS/Linux use :):
 *   java -cp "Necesse.jar;NecesseMapGen.jar" NecesseMapGen --world "<save folder or .zip>" [options]
 */
public class NecesseMapGen {

    static final int MAP = 256;          // tiles per .mapdata region
    static final int MARGIN = 32;        // extra tiles loaded around each map region so edges blend correctly

    // Registries in the order GlobalData.loadAll() registers them (PacketRegistry is skipped: it needs networking).
    static final String[] REGISTRIES = {
      "necesse.engine.registries.GNDRegistry",
      "necesse.engine.registries.DamageTypeRegistry",
      "necesse.engine.registries.LevelRegistry",
      "necesse.engine.registries.LevelLayerRegistry",
      "necesse.engine.registries.RegionLayerRegistry",
      "necesse.engine.registries.ObjectLayerRegistry",
      "necesse.engine.registries.GlobalIngredientRegistry",
      "necesse.engine.registries.MusicRegistry",
      "necesse.engine.registries.TileRegistry",
      "necesse.engine.registries.ObjectRegistry",
      "necesse.engine.registries.LogicGateRegistry",
      "necesse.engine.registries.BiomeRegistry",
      "necesse.engine.registries.IncursionDataRegistry",
      "necesse.engine.registries.IncursionBiomeRegistry",
      "necesse.engine.registries.UniqueIncursionModifierRegistry",
      "necesse.gfx.ThemeColorRegistry",
      "necesse.engine.registries.BuffRegistry",
      "necesse.engine.registries.RecipeTechRegistry",
      "necesse.engine.registries.ItemRegistry",
      "necesse.engine.registries.EnchantmentRegistry",
      "necesse.engine.registries.MobRegistry",
      "necesse.engine.registries.PickupRegistry",
      "necesse.engine.registries.ProjectileRegistry",
      "necesse.engine.registries.ProjectileModifierRegistry",
      "necesse.engine.registries.WorldEventRegistry",
      "necesse.engine.registries.LevelEventRegistry",
      "necesse.engine.registries.LevelDataRegistry",
      "necesse.engine.registries.WorldDataRegistry",
      "necesse.engine.registries.WorldPresetRegistry",
      "necesse.engine.registries.JobTypeRegistry",
      "necesse.engine.registries.LevelJobRegistry",
      "necesse.engine.registries.SettlerRegistry",
      "necesse.engine.registries.SettlerPersonalityRegistry",
      "necesse.engine.registries.SettlerRomancePersonalityRegistry",
      "necesse.engine.registries.RomanceActivitiesRegistry",
      "necesse.engine.registries.SettlerDialogueRegistry",
      "necesse.engine.registries.SettlerThoughtRegistry",
      "necesse.level.maps.levelData.settlementData.jobCondition.JobConditionRegistry",
      "necesse.engine.registries.ContainerRegistry",
      "necesse.engine.registries.PacketRegistry",
      "necesse.engine.registries.QuestRegistry",
      "necesse.engine.registries.StoryObjectiveRegistry",
      "necesse.engine.registries.JournalChallengeRegistry",
      "necesse.engine.registries.JournalRegistry",
      "necesse.engine.registries.IncursionPerksRegistry",
      "necesse.engine.registries.UniqueIncursionRewardsRegistry",
      "necesse.engine.registries.ExpeditionMissionRegistry",
      "necesse.level.maps.levelData.settlementData.notifications.SettlementNotificationRegistry",
      "necesse.level.maps.levelData.settlementData.zones.SettlementWorkZoneRegistry",
      "necesse.engine.registries.SettlementStorageIndexRegistry",
      "necesse.engine.registries.MapIconRegistry",
      "necesse.gfx.gameIcon.GameEmoteRegistry"
    };

    // ---- headless level classes: identical to the game's, minus the renderer they would otherwise build ----
    public static class HeadlessSurface extends SurfaceLevel {
        public HeadlessSurface(LevelIdentifier id, int w, int h, WorldEntity we) { super(id, w, h, we); }
        @Override public necesse.gfx.drawables.LevelDrawUtils constructLevelDrawUtils() { return null; }
    }
    public static class HeadlessCave extends CaveLevel {
        public HeadlessCave(LevelIdentifier id, int w, int h, WorldEntity we) { super(id, w, h, we); }
        @Override public necesse.gfx.drawables.LevelDrawUtils constructLevelDrawUtils() { return null; }
    }
    public static class HeadlessDeepCave extends DeepCaveLevel {
        public HeadlessDeepCave(LevelIdentifier id, int w, int h, WorldEntity we) { super(id, w, h, we); }
        @Override public necesse.gfx.drawables.LevelDrawUtils constructLevelDrawUtils() { return null; }
    }

    // ---- options ----
    String seed, world, outDir = "generated-map", explored;
    List<String> levels = new ArrayList<>(Collections.singletonList("surface"));
    int cx = 0, cy = 0, radius = 4;
    int[] area;  // x0,y0,x1,y1 in map-region coordinates, inclusive
    boolean centerGiven;

    public static void main(String[] args) throws Exception {
        NecesseMapGen g = new NecesseMapGen();
        try { g.parse(args); }
        catch (IllegalArgumentException e) { System.out.println("Error: " + e.getMessage() + "\n"); usage(); System.exit(1); }
        g.run();
    }

    static void usage() {
        System.out.println(String.join("\n",
            "NecesseMapGen: draw any part of a Necesse world using the game's own generator.",
            "",
            "Usage (run from the Necesse install folder; on macOS/Linux use : instead of ;):",
            "  java -cp \"Necesse.jar;NecesseMapGen.jar\" NecesseMapGen --world <save> [options]",
            "",
            "  --world <path>     World save folder, its world.dat, or a .zip of it. Gives the seed and spawn.",
            "  --seed <text>      Use this world seed instead (as written in world.dat, e.g. 0v7EH).",
            "  --level <name>     surface, cave, deepcave or all. Default: surface.",
            "  --radius <n>       Map regions around the spawn to draw. Default 4 (a 9 x 9 block).",
            "  --center <x>,<y>   Center on this map region instead of the spawn.",
            "  --area x0,y0,x1,y1 Exact map-region range (inclusive). Overrides --radius and --center.",
            "  --explored <dir>   Folder with the game's own .mapdata files for this world. Explored areas",
            "                     are copied over the generated map and used to correct water colors.",
            "  --out <dir>        Output folder. Default: generated-map",
            "",
            "One map region is 256 x 256 tiles. Region 0x3 covers tiles x 0-255, y 768-1023."));
    }

    void parse(String[] a) {
        if (a.length == 0) throw new IllegalArgumentException("give --world or --seed");
        for (int i = 0; i < a.length; i++) {
            String k = a[i];
            if (k.equals("-h") || k.equals("--help")) { usage(); System.exit(0); }
            if (i + 1 >= a.length) throw new IllegalArgumentException(k + " needs a value");
            String v = a[++i];
            switch (k) {
                case "--world": world = v; break;
                case "--seed": seed = v; break;
                case "--out": outDir = v; break;
                case "--explored": explored = v; break;
                case "--radius": radius = Integer.parseInt(v); break;
                case "--center": { String[] p = v.split(","); cx = Integer.parseInt(p[0].trim()); cy = Integer.parseInt(p[1].trim()); centerGiven = true; break; }
                case "--area": { String[] p = v.split(","); if (p.length != 4) throw new IllegalArgumentException("--area needs x0,y0,x1,y1");
                    area = new int[4]; for (int j = 0; j < 4; j++) area[j] = Integer.parseInt(p[j].trim()); break; }
                case "--level": levels = v.equals("all") ? Arrays.asList("surface", "cave", "deepcave") : Arrays.asList(v.split(",")); break;
                default: throw new IllegalArgumentException("unknown option " + k);
            }
        }
        for (String l : levels) if (!Arrays.asList("surface", "cave", "deepcave").contains(l)) throw new IllegalArgumentException("unknown level " + l);
        if (seed == null && world == null) throw new IllegalArgumentException("give --world or --seed");
    }

    void run() throws Exception {
        int[] spawn = null;
        if (world != null) {
            String txt = readWorldDat(world);
            Matcher m = Pattern.compile("worldSeed\\s*=\\s*([^,\\s]+)").matcher(txt);
            if (!m.find()) throw new IOException("no worldSeed in world.dat");
            if (seed == null) seed = m.group(1);
            Matcher s = Pattern.compile("spawnTile\\s*=\\s*\\[\\s*(-?\\d+)\\s*,\\s*(-?\\d+)").matcher(txt);
            if (s.find()) spawn = new int[]{Integer.parseInt(s.group(1)), Integer.parseInt(s.group(2))};
        }
        if (area == null) {
            if (!centerGiven && spawn != null) { cx = Math.floorDiv(spawn[0], MAP); cy = Math.floorDiv(spawn[1], MAP); }
            area = new int[]{cx - radius, cy - radius, cx + radius, cy + radius};
        }
        int total = (area[2] - area[0] + 1) * (area[3] - area[1] + 1);
        System.out.println("Seed " + seed + (spawn != null ? ", spawn tile " + spawn[0] + "," + spawn[1] : ""));
        System.out.println("Area: map regions " + area[0] + "x" + area[1] + " to " + area[2] + "x" + area[3] + " (" + total + " per level)");

        System.out.print("Loading game data... ");
        long t0 = System.currentTimeMillis();
        initGame();
        System.out.println((System.currentTimeMillis() - t0) / 1000.0 + " s");

        for (String lvlName : levels) generateLevel(lvlName, total);
        System.out.println("Done. Open the '" + outDir + "' folder in the map viewer.");
    }

    // ---- game bootstrap ----
    static void initGame() throws Exception {
        PrintStream err = System.err, out = System.out;
        PrintStream sink = new PrintStream(new OutputStream() { public void write(int b) {} });
        System.setErr(sink); System.setOut(sink);  // the game logs missing translation files etc.; not relevant here
        try {
            java.lang.reflect.Field f = necesse.engine.platforms.Platform.class.getDeclaredField("modProviders");
            f.setAccessible(true); f.set(null, new ArrayList<>());
            necesse.engine.modLoader.ModLoader.disableMods = true;
            necesse.engine.modLoader.ModLoader.loadMods(true);
            necesse.engine.seasons.GameSeasons.loadSeasons();
            List<Object> regs = new ArrayList<>();
            List<String> failed = new ArrayList<>();
            for (String n : REGISTRIES) {
                Object r = Class.forName(n).getField("instance").get(null);
                regs.add(r);
                if (n.endsWith(".PacketRegistry")) continue;
                try { r.getClass().getMethod("registerCore").invoke(r); } catch (Throwable e) { failed.add(n); }
            }
            necesse.engine.registries.LevelRegistry.registerLevel("mapgensurface", HeadlessSurface.class);
            necesse.engine.registries.LevelRegistry.registerLevel("mapgencave", HeadlessCave.class);
            necesse.engine.registries.LevelRegistry.registerLevel("mapgendeepcave", HeadlessDeepCave.class);
            for (Object r : regs) { try { r.getClass().getMethod("closeRegistry").invoke(r); } catch (Throwable e) { /* already closed */ } }
            try { necesse.inventory.recipe.Recipes.loadDefaultRecipes(); necesse.inventory.recipe.Recipes.closeModRecipeRegistry(); }
            catch (Throwable e) { failed.add("recipes"); }  // only used by a few structures' loot
            // Liquid colors normally come from a texture that is not in Necesse.jar. An empty table makes
            // each liquid fall back to its built-in color; --explored corrects the remaining difference.
            java.lang.reflect.Field lc = necesse.level.gameTile.LiquidTile.class.getDeclaredField("liquidColors");
            lc.setAccessible(true); lc.set(null, new Color[0]);
            if (!failed.isEmpty()) { System.setOut(out); System.out.println("\n  note: skipped " + failed); }
        } finally { System.setErr(err); System.setOut(out); }
    }

    Level newLevel(String name, WorldEntity we) {
        switch (name) {
            case "cave": return new HeadlessCave(LevelIdentifier.CAVE_IDENTIFIER, 0, 0, we);
            case "deepcave": return new HeadlessDeepCave(LevelIdentifier.DEEP_CAVE_IDENTIFIER, 0, 0, we);
            default: return new HeadlessSurface(LevelIdentifier.SURFACE_IDENTIFIER, 0, 0, we);
        }
    }

    // ---- generation ----
    void generateLevel(String name, int total) throws Exception {
        WorldEntity we = WorldEntity.getDebugWorldEntity();
        we.worldSeed = seed;
        Level lvl = newLevel(name, we);
        Path dir = Paths.get(outDir, name);
        Files.createDirectories(dir);
        Map<String, byte[]> seen = explored == null ? Collections.<String, byte[]>emptyMap() : loadExplored(Paths.get(explored), name);
        if (explored != null) System.out.println("[" + name + "] " + seen.size() + " explored map files found");

        Map<Integer, Map<Integer, Integer>> stats = new HashMap<>();
        PrintStream err = System.err;
        ErrorCounter ec = new ErrorCounter();
        int done = 0, failedTiles = 0;
        long start = System.currentTimeMillis();
        for (int ry = area[1]; ry <= area[3]; ry++) {
            for (int rx = area[0]; rx <= area[2]; rx++) {
                int x0 = rx * MAP, y0 = ry * MAP;
                System.setErr(ec);
                byte[] rgb;
                try {
                    for (int ty = y0 - MARGIN; ty < y0 + MAP + MARGIN; ty += 16)
                        for (int tx = x0 - MARGIN; tx < x0 + MAP + MARGIN; tx += 16)
                            lvl.regionManager.ensureTileIsLoaded(tx, ty);
                    lvl.biomeBlendingManager.updateBlends(x0 - MARGIN, y0 - MARGIN, x0 + MAP + MARGIN - 1, y0 + MAP + MARGIN - 1);
                    rgb = new byte[MAP * MAP * 3];
                    for (int y = 0; y < MAP; y++) for (int x = 0; x < MAP; x++) {
                        int tx = x0 + x, ty = y0 + y, i = (y * MAP + x) * 3;
                        Color c;
                        try {
                            // Same rule as the in-game map: an object's color wins, otherwise the tile's.
                            c = lvl.getObjectID(tx, ty) != 0 ? lvl.getObject(tx, ty).getMapColor(lvl, tx, ty) : null;
                            if (c == null) c = lvl.getTile(tx, ty).getMapColor(lvl, tx, ty);
                            if (c == null) c = Color.BLACK;
                        } catch (Throwable e) { failedTiles++; c = Color.MAGENTA; }
                        rgb[i] = (byte) c.getRed(); rgb[i + 1] = (byte) c.getGreen(); rgb[i + 2] = (byte) c.getBlue();
                    }
                } finally { System.setErr(err); }

                byte[] ex = seen.get(rx + "x" + ry);
                if (ex != null) collectStats(rgb, ex, stats);
                writeMapData(dir.resolve(rx + "x" + ry + ".mapdata"), rx, ry, rgb);

                // keep memory flat: drop game regions that the remaining map regions no longer need
                if (rx == area[2]) {  // end of a row: everything above the next row's margin is finished
                    int keepFromY = y0 + MAP - MARGIN - 16;
                    for (Region r : new ArrayList<>(lvl.regionManager.collectLoadedRegions()))
                        if (r.tileYOffset + r.tileHeight < keepFromY) lvl.regionManager.unloadRegion(r);
                }

                done++;
                long el = System.currentTimeMillis() - start;
                long eta = el / done * (total - done);
                System.out.printf("[%s] %d/%d  region %dx%d  (about %s left)%n", name, done, total, rx, ry, fmtTime(eta));
            }
        }
        if (ec.count > 0) System.out.println("[" + name + "] the generator reported " + ec.count + " problems (details in mapgen-errors.log)");
        if (failedTiles > 0) System.out.println("[" + name + "] " + failedTiles + " tiles had no map color (shown magenta)");
        ec.flushTo(Paths.get(outDir, "mapgen-errors.log"));

        if (!seen.isEmpty()) applyExplored(dir, seen, stats);
    }

    static String fmtTime(long ms) {
        long s = ms / 1000;
        return s < 90 ? s + " s" : (s / 60) + " min";
    }

    // ---- explored data: color correction and merge ----
    static void collectStats(byte[] gen, byte[] ex, Map<Integer, Map<Integer, Integer>> stats) {
        for (int i = 0; i < gen.length; i += 3) {
            int e = rgbAt(ex, i);
            if (e == 0) continue;  // black = not explored
            Map<Integer, Integer> m = stats.computeIfAbsent(rgbAt(gen, i), k -> new HashMap<>());
            m.merge(e, 1, Integer::sum);
        }
    }

    void applyExplored(Path dir, Map<String, byte[]> seen, Map<Integer, Map<Integer, Integer>> stats) throws IOException {
        // A generated color is replaced when the explored map shows one other color for it almost everywhere.
        Map<Integer, Integer> fix = new HashMap<>();
        for (Map.Entry<Integer, Map<Integer, Integer>> e : stats.entrySet()) {
            int sum = 0, best = 0, bestColor = 0;
            for (Map.Entry<Integer, Integer> c : e.getValue().entrySet()) { sum += c.getValue(); if (c.getValue() > best) { best = c.getValue(); bestColor = c.getKey(); } }
            if (sum >= 100 && best >= sum * 0.85 && bestColor != e.getKey()) fix.put(e.getKey(), bestColor);
        }
        for (Map.Entry<Integer, Integer> f : fix.entrySet())
            System.out.printf("  color correction #%06x -> #%06x%n", f.getKey(), f.getValue());
        int merged = 0;
        try (DirectoryStream<Path> ds = Files.newDirectoryStream(dir, "*.mapdata")) {
            for (Path p : ds) {
                String key = p.getFileName().toString().replace(".mapdata", "");
                byte[] ex = seen.get(key);
                if (fix.isEmpty() && ex == null) continue;
                byte[] rgb = readMapData(p).get(key);
                if (rgb == null) continue;
                for (int i = 0; i < rgb.length; i += 3) {
                    int c = rgbAt(rgb, i);
                    Integer to = fix.get(c);
                    if (to != null) setRgb(rgb, i, to);
                    if (ex != null && rgbAt(ex, i) != 0) { rgb[i] = ex[i]; rgb[i + 1] = ex[i + 1]; rgb[i + 2] = ex[i + 2]; }
                }
                String[] xy = key.split("x");
                writeMapData(p, Integer.parseInt(xy[0]), Integer.parseInt(xy[1]), rgb);
                if (ex != null) merged++;
            }
        }
        System.out.println("  copied your explored map into " + merged + " regions");
    }

    static int rgbAt(byte[] b, int i) { return ((b[i] & 255) << 16) | ((b[i + 1] & 255) << 8) | (b[i + 2] & 255); }
    static void setRgb(byte[] b, int i, int c) { b[i] = (byte) (c >> 16); b[i + 1] = (byte) (c >> 8); b[i + 2] = (byte) c; }

    static Map<String, byte[]> loadExplored(Path root, String level) throws IOException {
        // Accept either a folder of .mapdata files or a parent folder with one subfolder per level.
        Path sub = root.resolve(level);
        Path dir = Files.isDirectory(sub) ? sub : root;
        Map<String, byte[]> out = new HashMap<>();
        if (!Files.isDirectory(dir)) return out;
        try (DirectoryStream<Path> ds = Files.newDirectoryStream(dir, "*.mapdata")) {
            for (Path p : ds) {
                try { out.putAll(readMapData(p)); } catch (Exception e) { System.out.println("  could not read " + p + ": " + e.getMessage()); }
            }
        }
        return out;
    }

    // ---- .mapdata format: "<x>x<y> = { width = 256, height = 256, colors = <base64url(zlib(rgb))> }" ----
    static void writeMapData(Path p, int rx, int ry, byte[] rgb) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        try (DeflaterOutputStream dz = new DeflaterOutputStream(bo, new Deflater(9))) { dz.write(rgb); }
        String b64 = Base64.getUrlEncoder().withoutPadding().encodeToString(bo.toByteArray());
        String s = rx + "x" + ry + " = {\n\twidth = " + MAP + ",\n\theight = " + MAP + ",\n\tcolors = " + b64 + "\n}";
        Files.write(p, s.getBytes(StandardCharsets.UTF_8));
    }

    static Map<String, byte[]> readMapData(Path p) throws IOException {
        String s = new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
        Matcher m = Pattern.compile("(-?\\d+)\\s*x\\s*(-?\\d+)\\s*=\\s*\\{([^}]*)\\}").matcher(s);
        Map<String, byte[]> out = new HashMap<>();
        while (m.find()) {
            Matcher w = Pattern.compile("width\\s*=\\s*(\\d+)").matcher(m.group(3)), h = Pattern.compile("height\\s*=\\s*(\\d+)").matcher(m.group(3));
            Matcher c = Pattern.compile("colors\\s*=\\s*([A-Za-z0-9_\\-+/=]+)").matcher(m.group(3));
            if (!w.find() || !h.find() || !c.find()) continue;
            if (Integer.parseInt(w.group(1)) != MAP || Integer.parseInt(h.group(1)) != MAP) continue;
            String b = c.group(1).replace('+', '-').replace('/', '_').replace("=", "");
            byte[] z = Base64.getUrlDecoder().decode(b);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            try (InflaterInputStream in = new InflaterInputStream(new ByteArrayInputStream(z))) {
                byte[] buf = new byte[65536]; int n; while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            }
            byte[] raw = bo.toByteArray();
            if (raw.length == MAP * MAP * 3) out.put(m.group(1) + "x" + m.group(2), raw);
        }
        return out;
    }

    // ---- world.dat lookup ----
    static String readWorldDat(String path) throws IOException {
        Path p = Paths.get(path);
        if (Files.isDirectory(p)) {
            Path d = p.resolve("world.dat");
            if (Files.exists(d)) return new String(Files.readAllBytes(d), StandardCharsets.UTF_8);
            try (DirectoryStream<Path> ds = Files.newDirectoryStream(p)) {
                for (Path c : ds) if (Files.exists(c.resolve("world.dat"))) return new String(Files.readAllBytes(c.resolve("world.dat")), StandardCharsets.UTF_8);
            }
            throw new IOException("no world.dat in " + p);
        }
        if (path.toLowerCase(Locale.ROOT).endsWith(".zip")) {
            try (ZipInputStream z = new ZipInputStream(Files.newInputStream(p))) {
                ZipEntry e;
                while ((e = z.getNextEntry()) != null) {
                    String n = e.getName().replace('\\', '/');
                    if (n.equals("world.dat") || n.endsWith("/world.dat")) {
                        ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[8192]; int k;
                        while ((k = z.read(buf)) > 0) bo.write(buf, 0, k);
                        return new String(bo.toByteArray(), StandardCharsets.UTF_8);
                    }
                }
            }
            throw new IOException("no world.dat in " + p);
        }
        return new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
    }

    // Collects generator error output so it does not flood the console.
    static class ErrorCounter extends PrintStream {
        int count;
        final StringBuilder log = new StringBuilder();
        ErrorCounter() { super(new ByteArrayOutputStream()); }
        @Override public void println(String s) { if (s != null && s.startsWith("Error generating")) count++; if (log.length() < 2_000_000) log.append(s).append('\n'); }
        @Override public void println(Object o) { println(String.valueOf(o)); }
        @Override public void print(String s) { if (log.length() < 2_000_000) log.append(s); }
        void flushTo(Path p) throws IOException { if (log.length() > 0) Files.write(p, log.toString().getBytes(StandardCharsets.UTF_8)); }
    }
}
