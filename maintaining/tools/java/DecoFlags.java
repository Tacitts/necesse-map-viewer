import necesse.engine.registries.*; import necesse.level.gameObject.*; import necesse.level.gameTile.*; import java.lang.reflect.*;
public class DecoFlags { static Object fv(Object o, String n) { for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) { try { Field f = c.getDeclaredField(n); f.setAccessible(true); return f.get(o); } catch (Exception e) {} } return null; }
 public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder s = new StringBuilder("{\"objects\":{"); boolean f = true;
  for (String n : a[0].split(",")) { GameObject o = ObjectRegistry.getObject(n);
    Object gt = fv(o, "growTiles"); String g = "";
    if (gt instanceof String[]) g = String.join(" ", (String[]) gt);
    else if (gt instanceof int[]) { for (int id : (int[]) gt) g += TileRegistry.getTile(id).getStringID() + " "; }
    Object ms = null; try { necesse.entity.objectEntity.ObjectEntity oe = o.getNewObjectEntity(null, 0, 0); if (oe != null) ms = fv(oe, "maxStage"); } catch (Throwable e) { ms = "ERR"; }
    s.append(f ? "" : ",").append("\"" + n + "\":{\"liq\":" + fv(o, "canPlaceOnLiquid") + ",\"shore\":" + fv(o, "canPlaceOnShore") + ",\"grow\":\"" + g.trim() + "\",\"maxStage\":" + (ms == null ? "null" : "\"" + ms + "\"") + ",\"isGrass\":" + (o instanceof GrassObject) + "}"); f = false; }
  s.append("},\"tiles\":{"); f = true;
  for (GameTile t : TileRegistry.getTiles()) { if (t == null) continue; s.append(f ? "" : ",").append("\"" + t.getStringID() + "\":[" + t.isLiquid + "," + t.overridesCannotPlaceOnLiquid + "," + t.overridesCannotPlaceOnShore + "," + t.isOrganic + "]"); f = false; }
  System.out.println(s.append("}}")); }}
