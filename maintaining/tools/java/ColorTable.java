import java.io.*;
public class ColorTable { public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder sb = new StringBuilder("{\"tiles\":{"); boolean f = true;
  for (necesse.level.gameTile.GameTile t : necesse.engine.registries.TileRegistry.getTiles()) { java.awt.Color c = t.mapColor;
    sb.append(f?"":",").append("\"").append(t.getStringID()).append("\":").append(c == null ? "null" : String.format("\"#%06x\"", c.getRGB() & 0xFFFFFF)); f = false; }
  sb.append("},\"liquids\":["); f = true;
  for (necesse.level.gameTile.GameTile t : necesse.engine.registries.TileRegistry.getTiles()) if (t instanceof necesse.level.gameTile.LiquidTile) { sb.append(f?"":",").append("\"").append(t.getStringID()).append("\""); f = false; }
  sb.append("],\"objects\":{"); f = true;
  for (necesse.level.gameObject.GameObject o : necesse.engine.registries.ObjectRegistry.getObjects()) { java.awt.Color c = o.mapColor;
    sb.append(f?"":",").append("\"").append(o.getStringID()).append("\":").append(c == null ? "null" : String.format("\"#%06x\"", c.getRGB() & 0xFFFFFF)); f = false; }
  sb.append("}}");
  try (Writer w = new FileWriter("../port/colortable.json")) { w.write(sb.toString()); }
  System.out.println("COLORS written");
} }
