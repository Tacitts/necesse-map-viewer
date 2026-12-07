import necesse.engine.registries.*; import necesse.level.gameObject.*; import necesse.level.maps.presets.*; import necesse.level.maps.presets.set.*;
import necesse.level.maps.multiTile.*; import java.util.*; import java.io.*; import java.nio.file.*; import java.lang.reflect.*;
public class VExport {
  static String q(String s) { return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"").replace("\n", "\\n") + "\""; }
  static void ops(PresetSet<?> s, StringBuilder b) {
    if (s.objectArrays != null) for (int[] a : s.objectArrays) { if (a == null) { b.append("[\"oN\"],"); continue; } b.append("[\"o\""); for (int v : a) b.append(',').append(v); b.append("],"); }
    else b.append("[\"oNULL\"],");
    if (s.tileArrays != null) for (int[] a : s.tileArrays) { if (a == null) { b.append("[\"tN\"],"); continue; } b.append("[\"t\""); for (int v : a) b.append(',').append(v); b.append("],"); }
    else b.append("[\"tNULL\"],");
    if (s.nestedSetArrays != null) for (PresetSet<?>[] arr : s.nestedSetArrays) { b.append("[\"n\","); if (arr == null) b.append("null"); else { b.append('['); for (int i = 0; i < arr.length; i++) { if (i > 0) b.append(','); b.append("{\"cls\":" + q(arr[i].getClass().getSimpleName()) + ",\"ops\":["); StringBuilder c = new StringBuilder(); ops(arr[i], c); if (c.length() > 0) c.setLength(c.length() - 1); b.append(c).append("]}"); } b.append(']'); } b.append("],"); }
  }
  static String map(HashMap<String, Integer> m) { StringBuilder b = new StringBuilder("["); boolean f = true; for (Map.Entry<String, Integer> e : m.entrySet()) { if (!f) b.append(','); f = false; b.append("[" + q(e.getKey()) + "," + e.getValue() + "]"); } return b.append(']').toString(); }
  public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
    StringBuilder b = new StringBuilder("{");
    String[] tn = TileRegistry.getTileStringIDs(), on = ObjectRegistry.getObjectStringIDs();
    b.append("\"tiles\":["); for (int i = 0; i < tn.length; i++) { if (i > 0) b.append(','); b.append(q(tn[i])); } b.append("],");
    b.append("\"objects\":["); for (int i = 0; i < on.length; i++) { if (i > 0) b.append(','); b.append(q(on[i])); } b.append("],");
    b.append("\"layers\":" + ObjectLayerRegistry.getTotalLayers() + ",");
    // mirror data for every object and rotation: [mxdx,mxdy,mxrot,mydx,mydy,myrot] or null when that mirror throws
    b.append("\"multi\":{"); boolean first = true;
    for (int id = 0; id < on.length; id++) { GameObject o = ObjectRegistry.getObject(id); if (o == null) continue;
      StringBuilder e = new StringBuilder("["); boolean trivial = true;
      for (int r = 0; r < 4; r++) { MultiTile mt = o.getMultiTile(r); java.awt.Point px = mt.getMirrorXPosOffset(), py = mt.getMirrorYPosOffset();
        if (r > 0) e.append(',');
        e.append('[').append(px == null ? "null,null" : px.x + "," + px.y).append(',').append(mt.getXMirrorRotation()).append(',').append(py == null ? "null,null" : py.x + "," + py.y).append(',').append(mt.getYMirrorRotation()).append(']');
        int xr = r == 1 ? 3 : r == 3 ? 1 : r, yr = r == 0 ? 2 : r == 2 ? 0 : r;
        if (px == null || py == null || px.x != 0 || px.y != 0 || py.x != 0 || py.y != 0 || mt.getXMirrorRotation() != xr || mt.getYMirrorRotation() != yr) trivial = false; }
      e.append(']');
      if (trivial) continue;
      if (!first) b.append(','); first = false; b.append('"').append(id).append("\":").append(e); }
    b.append("},");
    // preset scripts loaded through the game's own loader
    b.append("\"presets\":{"); first = true;
    for (File f : new File(a[0]).listFiles()) { String n = f.getName().replace(".txt", ""); Preset p = new Preset(new String(Files.readAllBytes(f.toPath())));
      if (!first) b.append(','); first = true == false ? true : false; first = false;
      b.append(q(n)).append(":{\"w\":" + p.width + ",\"h\":" + p.height + ",\"tiles\":" + Arrays.toString(p.tiles).replace(" ", ""));
      b.append(",\"objects\":["); for (int l = 0; l < p.objects.length; l++) { if (l > 0) b.append(','); b.append(Arrays.toString(p.objects[l]).replace(" ", "")); } b.append(']');
      b.append(",\"rot\":" + Arrays.toString(p.objectRotations[0]).replace(" ", "") + "}"); }
    b.append("},");
    // village sets: replace ops, in the order PresetSet.replaceWith walks them
    b.append("\"sets\":{"); first = true;
    for (Field f : VillageSet.class.getDeclaredFields()) { if (!Modifier.isStatic(f.getModifiers()) || f.getType() != VillageSet.class) continue;
      VillageSet s = (VillageSet) f.get(null); StringBuilder c = new StringBuilder(); ops(s, c); if (c.length() > 0) c.setLength(c.length() - 1);
      if (!first) b.append(','); first = false; b.append(q(f.getName())).append(":{\"path\":" + s.pathTile + ",\"id\":" + System.identityHashCode(s) + ",\"ops\":[").append(c).append("]}"); }
    b.append("},");
    b.append("\"biomeSets\":{"); first = true;
    for (String bn : new String[]{"forest", "plains", "desert", "swamp", "snow"}) { necesse.level.maps.biomes.Biome bi = BiomeRegistry.getBiome(bn); VillageSet[] vs = bi.getVillageSets();
      if (!first) b.append(','); first = false; b.append("\"" + bi.getID() + "\":");
      if (vs == null) { b.append("null"); continue; } b.append('[');
      for (int i = 0; i < vs.length; i++) { if (i > 0) b.append(','); String nm = "?"; for (Field f : VillageSet.class.getDeclaredFields()) if (Modifier.isStatic(f.getModifiers()) && f.get(null) == vs[i]) nm = f.getName(); b.append(q(nm)); } b.append(']'); }
    b.append("},");
    b.append("\"paintings\":{");
    String[] pn = {"epicPaintings", "rarePaintings", "largeRarePaintings", "uncommonPaintings", "commonPaintings"};
    for (int i = 0; i < pn.length; i++) { if (i > 0) b.append(','); b.append(q(pn[i])).append(':').append(map((HashMap<String, Integer>) necesse.inventory.lootTable.presets.PaintingSelectionTable.class.getField(pn[i]).get(null))); }
    b.append("},\"carpets\":" + map(necesse.inventory.lootTable.presets.CarpetSelectionTable.carpets) + ",");
    b.append("\"ropable\":{");
    String[] mobs = {"cow", "bull", "sheep", "ram", "chicken", "rooster"};
    for (int i = 0; i < mobs.length; i++) { if (i > 0) b.append(','); b.append(q(mobs[i]) + ":" + (MobRegistry.getMob(mobs[i], null) instanceof necesse.entity.mobs.friendly.FriendlyRopableMob)); }
    b.append("}}");
    Files.write(Paths.get(a[1]), b.toString().getBytes("UTF-8"));
    System.out.println("VEXPORT " + b.length());
  }
}
