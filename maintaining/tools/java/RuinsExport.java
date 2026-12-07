import necesse.level.maps.presets.*; import necesse.level.maps.presets.caveRooms.*; import necesse.level.maps.presets.set.*;
import necesse.engine.util.*; import necesse.engine.registries.*; import necesse.level.maps.multiTile.*; import java.util.*; import java.io.*;
public class RuinsExport {
  // a random that never removes anything: ruins logic sees chance 0
  static GameRandom zero() { return new GameRandom(1) { public float getFloatBetween(float a, float b) { return 0f; } }; }
  static String q(String s) { return "\"" + s + "\""; }
  public static void main(String[] a) throws Exception {
    NecesseMapGen.initGame();
    String[] furn = {"oak", "spruce", "pine", "palm", "birch", "maple"};
    StringBuilder sb = new StringBuilder("{");
    for (int L = 0; L < CaveRuins.caveRuinGetters.size(); L++) {
      for (String fn : furn) {
        FurnitureSet fs = (FurnitureSet) FurnitureSet.class.getField(fn).get(null);
        for (String wn : new String[]{"stone", "wood"}) {
          WallSet ws = (WallSet) WallSet.class.getField(wn).get(null);
          CaveRuins p = CaveRuins.caveRuinGetters.get(L).get(zero(), ws, fs, "stonefloor", necesse.inventory.lootTable.LootTablePresets.basicCaveRuinsChest, new java.util.concurrent.atomic.AtomicInteger(0));
          if (sb.length() > 1) sb.append(',');
          sb.append(q(L + ":" + fn + ":" + wn)).append(":{\"w\":").append(p.width).append(",\"h\":").append(p.height).append(",\"chest\":").append(q(ObjectRegistry.getObject(fs.chest).getStringID())).append(",\"cells\":[");
          boolean first = true;
          for (int x = 0; x < p.width; x++) for (int y = 0; y < p.height; y++) {
            int o = p.getObject(x, y), t = p.getTile(x, y);
            if (!first) sb.append(','); first = false;
            if (o == -1) { sb.append("[-1,").append(t == -1 ? 0 : (t == necesse.engine.registries.TileRegistry.stoneFloorID ? 2 : 1)).append("]"); continue; }
            if (o == fs.chest) { sb.append("[-2,").append(t == -1 ? 0 : (t == necesse.engine.registries.TileRegistry.stoneFloorID ? 2 : 1)).append("]"); continue; }
            MultiTile mt = ObjectRegistry.getObject(o).getMultiTile(p.getObjectRotation(x, y));
            sb.append("[").append(o).append(",").append(t == -1 ? 0 : (t == necesse.engine.registries.TileRegistry.stoneFloorID ? 2 : 1)).append(",").append(mt.isMaster ? 1 : 0).append(",[");
            boolean f2 = true;
            if (mt.isMaster) for (MultiTile.CoordinateValue<Integer> cv : mt.getIDs(x, y)) { if (!f2) sb.append(','); f2 = false; sb.append(cv.tileX).append(',').append(cv.tileY).append(',').append(cv.value); }
            sb.append("]]");
          }
          sb.append("],\"tf\":{");
          // chest position and size after mirror x/y and rotation, as the game resolves them
          PresetRotation[] rots = {PresetRotation.CLOCKWISE, PresetRotation.ANTI_CLOCKWISE, PresetRotation.HALF_180, null};
          boolean f3 = true;
          for (int mx = 0; mx < 2; mx++) for (int my = 0; my < 2; my++) for (int ri = 0; ri < 4; ri++) {
            Preset q2 = CaveRuins.caveRuinGetters.get(L).get(zero(), ws, fs, "stonefloor", necesse.inventory.lootTable.LootTablePresets.basicCaveRuinsChest, new java.util.concurrent.atomic.AtomicInteger(0));
            if (mx == 1) q2 = q2.tryMirrorX(); if (my == 1) q2 = q2.tryMirrorY(); q2 = q2.tryRotate(rots[ri]);
            Preset.CustomApplyTile ca = null;
            for (Object c : q2.customApplies) if (c instanceof Preset.CustomApplyTile) ca = (Preset.CustomApplyTile) c;
            if (!f3) sb.append(','); f3 = false;
            java.lang.reflect.Field fx = Preset.CustomApplyTile.class.getField("tileX"), fy = Preset.CustomApplyTile.class.getField("tileY");
            sb.append(q(mx + "" + my + ri)).append(":[").append(q2.width).append(',').append(q2.height).append(',').append(fx.get(ca)).append(',').append(fy.get(ca)).append(']');
          }
          sb.append("}}");
        }
      }
    }
    try (Writer w = new FileWriter("ruins.json")) { w.write(sb.append('}').toString()); }
    System.out.println("RUINS ok");
  }
}
