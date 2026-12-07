import necesse.level.maps.*; import necesse.engine.util.LevelIdentifier; import java.io.*;
// LDump seed level x0 y0 w h out : tile|object (layer 0) per cell after the game generated the area
public class LDump { public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  necesse.engine.world.WorldEntity we = necesse.engine.world.WorldEntity.getDebugWorldEntity(); we.worldSeed = a[0];
  String lvName = a[1];
  Level lv = lvName.equals("cave") ? new NecesseMapGen.HeadlessCave(LevelIdentifier.CAVE_IDENTIFIER, 0, 0, we)
           : lvName.equals("deepcave") ? new NecesseMapGen.HeadlessDeepCave(LevelIdentifier.DEEP_CAVE_IDENTIFIER, 0, 0, we)
           : new NecesseMapGen.HeadlessSurface(LevelIdentifier.SURFACE_IDENTIFIER, 0, 0, we);
  int x0 = Integer.parseInt(a[2]), y0 = Integer.parseInt(a[3]), w = Integer.parseInt(a[4]), h = Integer.parseInt(a[5]);
  java.util.List<int[]> pts = new java.util.ArrayList<>();
  for (int y = y0 - 32; y < y0 + h + 32; y += 16) for (int x = x0 - 32; x < x0 + w + 32; x += 16) pts.add(new int[]{x, y});
  if (a.length > 7 && a[7].equals("rev")) java.util.Collections.reverse(pts);
  if (a.length > 7 && a[7].equals("center")) { int cx = x0 + w / 2, cy = y0 + h / 2; pts.sort((p, q) -> Integer.compare(Math.abs(p[0] - cx) + Math.abs(p[1] - cy), Math.abs(q[0] - cx) + Math.abs(q[1] - cy))); }
  for (int[] p : pts) lv.regionManager.ensureTileIsLoaded(p[0], p[1]);
  try (PrintWriter pw = new PrintWriter(new FileWriter(a[6]))) {
    for (int y = y0; y < y0 + h; y++) { StringBuilder sb = new StringBuilder();
      for (int x = x0; x < x0 + w; x++) { if (x > x0) sb.append(' '); sb.append(lv.getTile(x, y).getStringID()).append('|').append(lv.getObject(x, y).getStringID()); }
      pw.println(sb); } }
  System.out.println("LDUMP ok " + lv.getSeed());
}}
