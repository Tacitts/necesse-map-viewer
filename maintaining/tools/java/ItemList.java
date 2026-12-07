import java.io.*;
public class ItemList { public static void main(String[] a) throws Exception { NecesseMapGen.initGame();
  StringBuilder sb = new StringBuilder();
  necesse.engine.registries.ItemRegistry.streamItems().forEach(it -> {
    String obj = "";
    try { if (it instanceof necesse.inventory.item.placeableItem.objectItem.ObjectItem) { java.lang.reflect.Field f = null;
      for (Class<?> c = it.getClass(); c != null && f == null; c = c.getSuperclass()) for (java.lang.reflect.Field ff : c.getDeclaredFields()) if (necesse.level.gameObject.GameObject.class.isAssignableFrom(ff.getType())) { f = ff; break; }
      if (f != null) { f.setAccessible(true); obj = ((necesse.level.gameObject.GameObject) f.get(it)).getStringID(); } } } catch (Throwable e) { obj = "ERR"; }
    String name = ""; try { name = it.getDisplayName(it.getDefaultItem(null, 1)); } catch (Throwable e) { name = "ERR:" + e; }
    String rar = ""; try { rar = String.valueOf(it.getRarity(it.getDefaultItem(null, 1))); } catch (Throwable e) {}
    sb.append(it.getStringID()).append('\t').append(it.getClass().getSimpleName()).append('\t').append(obj).append('\t').append(rar).append('\t').append(name).append('\n');
  });
  try (Writer w = new FileWriter("items.tsv")) { w.write(sb.toString()); }
  System.out.println("ITEMS written");
} }
