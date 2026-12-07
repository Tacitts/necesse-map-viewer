import necesse.engine.registries.*; import necesse.level.gameObject.*; import necesse.level.gameTile.*; import java.lang.reflect.*; import java.util.*;
public class DecoFlags2 { static Object fv(Object o, String n) { for (Class<?> c = o.getClass(); c != null; c = c.getSuperclass()) { try { Field f = c.getDeclaredField(n); f.setAccessible(true); return f.get(o); } catch (Exception e) {} } return null; }
 public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder s = new StringBuilder("{"); boolean f = true;
  for (String n : a[0].split(",")) { GameObject o = ObjectRegistry.getObject(n);
    Object gv = fv(o, "grassValidTileIDs"); String g = "null";
    if (gv instanceof Collection) { g = "["; boolean ff = true; for (Object id : (Collection<?>) gv) { g += (ff ? "" : ",") + "\"" + TileRegistry.getTile((Integer) id).getStringID() + "\""; ff = false; } g += "]"; }
    String st = ""; for (Class<?> c = o.getClass(); c != null && c != GameObject.class; c = c.getSuperclass()) for (Field fl : c.getDeclaredFields()) if (fl.getName().toLowerCase().contains("stage") && !Modifier.isStatic(fl.getModifiers())) { fl.setAccessible(true); st += ",\"" + fl.getName() + "\":\"" + fl.get(o) + "\""; }
    s.append(f ? "" : ",").append("\"" + n + "\":{\"density\":" + fv(o, "density") + ",\"valid\":" + g + ",\"organic\":" + fv(o, "playerCanPlaceOnOrganic") + ",\"isGrass\":" + fv(o, "isGrass") + ",\"isTree\":" + fv(o, "isTree") + ",\"tlIgnored\":" + fv(o, "objectTileLayerIgnored") + ",\"cls\":\"" + o.getClass().getSimpleName() + "\"" + st + "}"); f = false; }
  System.out.println(s.append("}")); }}
