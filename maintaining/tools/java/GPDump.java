import necesse.engine.registries.*; import necesse.engine.world.worldPresets.*; import java.lang.reflect.*; import java.util.*;
public class GPDump {
  static Object get(Object o, String f) throws Exception { Class<?> c = o.getClass(); while (c != null) { try { Field x = c.getDeclaredField(f); x.setAccessible(true); return x.get(o); } catch (NoSuchFieldException e) { c = c.getSuperclass(); } } return null; }
  public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
    StringBuilder out = new StringBuilder("{");
    boolean firstW = true;
    for (String wid : new String[]{"surfacepresets", "cavepresets", "deepcavepresets"}) {
      WorldPreset wp = WorldPresetRegistry.getPreset(wid);
      ArrayList<?> list = (ArrayList<?>) get(wp, "presets");
      if (!firstW) out.append(','); firstW = false;
      out.append('"').append(wid).append("\":{\"ppr\":").append(get(wp, "presetsPerRegion")).append(",\"list\":[");
      boolean f = true;
      for (Object rg : list) {
        int tickets = (Integer) get(rg, "tickets"); GenerationPreset<?> gp = (GenerationPreset<?>) get(rg, "preset");
        if (!f) out.append(','); f = false;
        out.append("{\"cls\":\"").append(gp.getClass().getSimpleName()).append("\",\"t\":").append(tickets).append(",\"biomes\":").append(get(gp, "biomeIDs").toString().replace(" ", ""));
        if (gp instanceof SimpleGenerationPreset) {
          WorldPresetTester t = (WorldPresetTester) get(gp, "tester");
          out.append(",\"att\":").append(get(gp, "placeAttempts")).append(",\"mx\":").append(get(gp, "randomizeMirrorX")).append(",\"my\":").append(get(gp, "randomizeMirrorY"))
             .append(",\"rot\":").append(get(gp, "randomizeRotation")).append(",\"all\":").append(get(gp, "checkCanPlaceForAllOptions"))
             .append(",\"chk\":\"").append(get(gp, "occupiedSpaceChecks")).append("\",\"set\":\"").append(get(gp, "occupiedSpaceSets")).append("\",\"w\":").append(t.width).append(",\"h\":").append(t.height).append(",\"pred\":[");
          boolean pf = true;
          for (WorldApplyPredicate p : t.applyPredicates) { if (!pf) out.append(','); pf = false;
            if (p instanceof WorldApplyAreaPredicate) { WorldApplyAreaPredicate q = (WorldApplyAreaPredicate) p; out.append("[\"A\",").append(q.startX).append(',').append(q.startY).append(',').append(q.endX).append(',').append(q.endY).append(',').append(q.dir).append(",\"").append(q.test.getClass().getName()).append("\"]"); }
            else if (p instanceof WorldApplySinglePredicate) { WorldApplySinglePredicate q = (WorldApplySinglePredicate) p; out.append("[\"S\",").append(q.tileX).append(',').append(q.tileY).append(',').append(q.dir).append(",\"").append(q.test.getClass().getName()).append("\"]"); }
            else out.append("[\"?\",\"").append(p.getClass().getName()).append("\"]"); }
          out.append(']');
        }
        out.append('}');
      }
      out.append("]}");
    }
    out.append('}'); java.nio.file.Files.write(java.nio.file.Paths.get(a[0]), out.toString().getBytes()); System.out.println("GPDUMP ok"); }}
