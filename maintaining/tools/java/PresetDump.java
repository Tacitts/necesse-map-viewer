import necesse.engine.world.worldPresets.*; import necesse.engine.util.LevelIdentifier; import java.util.*; import java.io.*; import java.awt.*;
public class PresetDump {
  public static void main(String[] a) throws Exception {
    NecesseMapGen.initGame();
    necesse.engine.world.WorldEntity we = necesse.engine.world.WorldEntity.getDebugWorldEntity(); we.worldSeed = a[0];
    LevelIdentifier id = a[1].equals("cave") ? LevelIdentifier.CAVE_IDENTIFIER : a[1].equals("deepcave") ? LevelIdentifier.DEEP_CAVE_IDENTIFIER : LevelIdentifier.SURFACE_IDENTIFIER;
    int px = Integer.parseInt(a[2]), py = Integer.parseInt(a[3]);
    WorldPresetsRegion wr = we.getWorldPresets(px * 64, py * 64);
    LevelPresetsRegion lr = wr.getLevelRegions(id, 0);
    java.lang.reflect.Field f = LevelPresetsRegion.class.getDeclaredField("presets"); f.setAccessible(true);
    StringBuilder sb = new StringBuilder();
    for (Object o : (java.util.List<?>) f.get(lr)) {
      LevelPresetsRegion.PlaceableWorldPreset p = (LevelPresetsRegion.PlaceableWorldPreset) o;
      String dn = p.getDebugName(); sb.append(p.preset.getStringID() + (dn != null ? ":" + dn.replace("GenerationPreset", "") : "")).append(' ').append(p.index).append(' ').append(p.firstRegion.x).append(',').append(p.firstRegion.y);
      for (Rectangle r : p.getOccupiedTileRectangles()) sb.append(' ').append(r.x).append(',').append(r.y).append(',').append(r.width).append(',').append(r.height);
      sb.append('\n');
    }
    try (Writer w = new FileWriter(a[4])) { w.write(sb.toString()); }
    System.out.println("PRESETDUMP " + ((java.util.List<?>) f.get(lr)).size());
  }
}
