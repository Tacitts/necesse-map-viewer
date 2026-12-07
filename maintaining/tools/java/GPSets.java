import necesse.engine.registries.*; import necesse.engine.world.worldPresets.*; import java.lang.reflect.*; import java.util.*;
public class GPSets {
  static Object get(Object o, String f) throws Exception { Class<?> c = o.getClass(); while (c != null) { try { Field x = c.getDeclaredField(f); x.setAccessible(true); return x.get(o); } catch (NoSuchFieldException e) { c = c.getSuperclass(); } } return null; }
  static String nameOf(Object v) { if (v == null) return "null"; Class<?> c = v.getClass(); while (c != null) { for (Field f : c.getDeclaredFields()) { if (!Modifier.isStatic(f.getModifiers())) continue; try { f.setAccessible(true); if (f.get(null) == v) return c.getSimpleName() + "." + f.getName(); } catch (Throwable t) {} } c = c.getSuperclass(); } 
    if (v instanceof necesse.level.maps.biomes.Biome) return "biome:" + ((necesse.level.maps.biomes.Biome) v).getStringID(); return String.valueOf(v); }
  public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
    StringBuilder out = new StringBuilder("{"); boolean fw = true;
    for (String wid : new String[]{"surfacepresets", "cavepresets", "deepcavepresets"}) {
      ArrayList<?> list = (ArrayList<?>) get(WorldPresetRegistry.getPreset(wid), "presets");
      if (!fw) out.append(','); fw = false; out.append('"').append(wid).append("\":[");
      boolean f = true;
      for (Object rg : list) { Object gp = get(rg, "preset"); if (!f) out.append(','); f = false; out.append('{');
        boolean ff = true; Class<?> c = gp.getClass();
        while (c != null && c != GenerationPreset.class && c != SimpleGenerationPreset.class) {
          for (Field x : c.getDeclaredFields()) { if (Modifier.isStatic(x.getModifiers())) continue; x.setAccessible(true); Object v = x.get(gp); String s;
            if (v != null && v.getClass().isArray()) { StringBuilder b = new StringBuilder("["); int n = Array.getLength(v); for (int i = 0; i < n; i++) { if (i > 0) b.append(','); Object e = Array.get(v, i); b.append('"').append(e instanceof Integer || e instanceof String ? String.valueOf(e) : nameOf(e)).append('"'); } s = b.append(']').toString(); }
            else if (v instanceof Number || v instanceof Boolean) s = String.valueOf(v);
            else s = "\"" + nameOf(v).replace("\"", "'") + "\"";
            if (!ff) out.append(','); ff = false; out.append('"').append(x.getName()).append("\":").append(s); }
          c = c.getSuperclass(); }
        out.append('}'); }
      out.append(']'); }
    out.append('}'); java.nio.file.Files.write(java.nio.file.Paths.get(a[0]), out.toString().getBytes()); System.out.println("GPSETS ok"); }}
