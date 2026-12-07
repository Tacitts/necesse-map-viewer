import necesse.engine.registries.*; import necesse.level.gameObject.*; import necesse.level.maps.multiTile.*; import java.lang.reflect.*;
public class ObjInfo { public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder s = new StringBuilder("{\"objects\":{"); boolean f = true;
  for (String n : a[0].split(",")) { GameObject o = ObjectRegistry.getObject(n); if (o == null) { System.err.println("missing " + n); continue; }
    MultiTile mt = o.getMultiTile(0); String parts = "";
    try { java.util.List<?> l = (java.util.List<?>) MultiTile.class.getMethod("getAdjacentIDs", int.class, int.class, boolean.class).invoke(mt, 0, 0, true); parts = l.toString(); } catch (Throwable e) { parts = "?" + e.getClass().getSimpleName(); }
    s.append(f ? "" : ",").append("\"" + n + "\":{\"cls\":\"" + o.getClass().getName() + "\",\"mt\":\"" + mt.getClass().getSimpleName() + " " + mt.width + "x" + mt.height + " x" + mt.x + " y" + mt.y + "\",\"parts\":\"" + parts.replace("\"", "'") + "\",\"id\":" + o.getID() + "}"); f = false; }
  s.append("},\"tiles\":{"); f = true;
  for (Field fl : TileRegistry.class.getFields()) if (fl.getType() == int.class && Modifier.isStatic(fl.getModifiers())) { int id = fl.getInt(null); s.append(f ? "" : ",").append("\"" + fl.getName() + "\":\"" + TileRegistry.getTile(id).getStringID() + "\""); f = false; }
  s.append("},\"objfields\":{"); f = true;
  for (Field fl : ObjectRegistry.class.getFields()) if (fl.getType() == int.class && Modifier.isStatic(fl.getModifiers())) { int id = fl.getInt(null); GameObject o = ObjectRegistry.getObject(id); s.append(f ? "" : ",").append("\"" + fl.getName() + "\":\"" + (o == null ? "" : o.getStringID()) + "\""); f = false; }
  System.out.println(s.append("}}")); }}
