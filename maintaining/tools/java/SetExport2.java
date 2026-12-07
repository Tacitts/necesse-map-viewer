import necesse.engine.registries.*; import necesse.level.gameObject.*; import necesse.level.maps.presets.*; import necesse.level.maps.presets.set.*;
import necesse.level.maps.multiTile.*; import java.util.*; import java.io.*; import java.nio.file.*; import java.lang.reflect.*;
public class SetExport2 {
  static String q(String s) { return "\"" + s + "\""; }
  static IdentityHashMap<Object, String> names = new IdentityHashMap<>();
  static void ops(PresetSet<?> s, StringBuilder b) {
    if (s.objectArrays != null) for (int[] a : s.objectArrays) { if (a == null) { b.append("[\"oN\"],"); continue; } b.append("[\"o\""); for (int v : a) b.append(',').append(v); b.append("],"); }
    else b.append("[\"oNULL\"],");
    if (s.tileArrays != null) for (int[] a : s.tileArrays) { if (a == null) { b.append("[\"tN\"],"); continue; } b.append("[\"t\""); for (int v : a) b.append(',').append(v); b.append("],"); }
    else b.append("[\"tNULL\"],");
    if (s.nestedSetArrays != null) for (PresetSet<?>[] arr : s.nestedSetArrays) { b.append("[\"n\","); if (arr == null) b.append("null"); else { b.append('['); for (int i = 0; i < arr.length; i++) { if (i > 0) b.append(','); b.append("{\"cls\":" + q(arr[i].getClass().getSimpleName()) + ",\"ref\":" + q(names.getOrDefault(arr[i], "?")) + ",\"ops\":["); StringBuilder c = new StringBuilder(); ops(arr[i], c); if (c.length() > 0) c.setLength(c.length() - 1); b.append(c).append("]}"); } b.append(']'); } b.append("],"); }
  }
  public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
    String[] cls = a[1].split(",");
    for (String c : cls) { Class<?> k = Class.forName("necesse.level.maps.presets.set." + c);
      for (Field f : k.getDeclaredFields()) if (Modifier.isStatic(f.getModifiers()) && f.getType() == k) { f.setAccessible(true); names.put(f.get(null), c + "." + f.getName()); } }
    StringBuilder b = new StringBuilder("{\"sets\":{"); boolean first = true;
    for (String c : cls) { Class<?> k = Class.forName("necesse.level.maps.presets.set." + c);
      for (Field f : k.getDeclaredFields()) { if (!Modifier.isStatic(f.getModifiers()) || f.getType() != k) continue; f.setAccessible(true); Object s = f.get(null);
        if (!first) b.append(','); first = false;
        b.append(q(c + "." + f.getName())).append(":{\"fields\":{"); boolean ff = true;
        for (Field g : k.getFields()) { if (Modifier.isStatic(g.getModifiers())) continue; Object v = g.get(s); String val = null;
          if (v instanceof Integer) val = v.toString(); else if (v instanceof int[]) val = Arrays.toString((int[]) v).replace(" ", ""); else if (v instanceof PresetSet) val = q(names.getOrDefault(v, "?")); else if (v instanceof Boolean) val = v.toString();
          if (val == null) continue; if (!ff) b.append(','); ff = false; b.append(q(g.getName())).append(':').append(val); }
        StringBuilder o = new StringBuilder(); ops((PresetSet<?>) s, o); if (o.length() > 0) o.setLength(o.length() - 1);
        b.append("},\"ops\":[").append(o).append("]}"); } }
    b.append("},\"rotate\":{");
    String[] on = ObjectRegistry.getObjectStringIDs(); first = true;
    PresetRotation[] PR = { PresetRotation.CLOCKWISE, PresetRotation.ANTI_CLOCKWISE, PresetRotation.HALF_180 };
    for (int id = 0; id < on.length; id++) { GameObject o = ObjectRegistry.getObject(id); if (o == null) continue;
      StringBuilder e = new StringBuilder("["); boolean trivial = true;
      for (int r = 0; r < 4; r++) { MultiTile mt = o.getMultiTile(r); if (r > 0) e.append(',');
        e.append('[');
        for (int k = 0; k < 3; k++) { java.awt.Point p = mt.getPresetRotationOffset(PR[k]); int nr = mt.getPresetRotation(PR[k]); if (k > 0) e.append(',');
          e.append(p == null ? "null,null" : p.x + "," + p.y).append(',').append(nr);
          if (p == null || p.x != 0 || p.y != 0 || nr != ((r + PR[k].dirOffset) % 4)) trivial = false; }
        e.append(']'); }
      e.append(']'); if (trivial) continue;
      if (!first) b.append(','); first = false; b.append(q("" + id)).append(':').append(e); }
    b.append("},\"parts\":{"); first = true;
    for (int id = 0; id < on.length; id++) { GameObject o = ObjectRegistry.getObject(id); if (o == null) continue;
      StringBuilder e = new StringBuilder("["); boolean multi = false;
      for (int r = 0; r < 4; r++) { MultiTile mt = o.getMultiTile(r); if (r > 0) e.append(',');
        final StringBuilder pe = new StringBuilder("[" + (mt.isMaster ? 1 : 0));
        mt.streamIDs(0, 0).forEach(cv -> { pe.append(',').append(cv.tileX).append(',').append(cv.tileY).append(',').append(cv.value); });
        if (mt.streamIDs().count() > 1 || !mt.isMaster) multi = true;
        e.append(pe).append(']'); }
      if (!multi) continue;
      if (!first) b.append(','); first = false; b.append(q("" + id)).append(':').append(e).append(']'); }
    b.append("}}");
    Files.write(Paths.get(a[0]), b.toString().getBytes()); System.out.println("SETEXPORT2 " + b.length());
  }
}
