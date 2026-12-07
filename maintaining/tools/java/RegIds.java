import necesse.engine.registries.*;
public class RegIds { public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder sb = new StringBuilder(); int n = 0;
  for (int i = 0; i < 5000; i++) { necesse.level.gameObject.GameObject o; try { o = ObjectRegistry.getObject(i); } catch (Throwable e) { o = null; } if (o != null) { sb.append("O ").append(i).append(' ').append(o.getStringID()).append('\n'); n++; } }
  for (int i = 0; i < 2000; i++) { necesse.level.gameTile.GameTile t; try { t = TileRegistry.getTile(i); } catch (Throwable e) { t = null; } if (t != null) sb.append("T ").append(i).append(' ').append(t.getStringID()).append('\n'); }
  System.out.print(sb); }}
