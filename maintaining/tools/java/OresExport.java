import necesse.inventory.lootTable.*; import necesse.inventory.lootTable.lootItem.*; import necesse.engine.util.*;
import necesse.inventory.*; import necesse.inventory.item.*; import java.lang.reflect.*; import java.util.*; import java.io.*;
public class OresExport {
  static StringBuilder sb = new StringBuilder();
  static Set<String> itemIds = new TreeSet<>();
  static String q(String s) { return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""; }
  // records how an amount supplier uses the random
  static class Probe extends GameRandom { String rec = null; Probe() { super(1); }
    public int getIntBetween(int a, int b) { rec = "[\"between\"," + a + "," + b + "]"; return a; }
    public int getIntOffset(int a, int b) { rec = "[\"offset\"," + a + "," + b + "]"; return a; } }
  static Object get(Object o, Class<?> c, String f) throws Exception { Field x = c.getDeclaredField(f); x.setAccessible(true); return x.get(o); }
  static String node(Object n) throws Exception {
    if (n == null) return "null";
    Class<?> c = n.getClass();
    if (n instanceof LootTable) { StringBuilder b = new StringBuilder("{\"t\":\"table\",\"cls\":" + q(c.getSimpleName()) + ",\"items\":["); boolean f = true; for (Object o : ((LootTable) n).items) { if (!f) b.append(','); f = false; b.append(node(o)); } return b.append("]}").toString(); }
    if (n instanceof ChanceLootItemList) { return "{\"t\":\"chancelist\",\"chance\":" + ((ChanceLootItemList) n).chance + ",\"items\":" + list((List<?>) n) + "}"; }
    if (n instanceof ConditionLootItemList) { return "{\"t\":\"conditionlist\",\"items\":" + list((List<?>) n) + "}"; }
    if (n instanceof CountOfLootItems) { return "{\"t\":\"countof\",\"count\":" + get(n, CountOfLootItems.class, "count") + ",\"items\":" + list((List<?>) n) + "}"; }
    if (n instanceof OneOfLootItems) { return "{\"t\":\"oneof\",\"items\":" + list((List<?>) n) + "}"; }
    if (n instanceof LootItemList) { return "{\"t\":\"list\",\"cls\":" + q(c.getSimpleName()) + ",\"items\":" + list((List<?>) n) + "}"; }
    if (n instanceof OneOfTicketLootItems) { return "{\"t\":\"tickets\",\"entries\":" + tickets(n) + "}"; }
    if (n instanceof CountOfTicketLootItems) {
      StringBuilder b = new StringBuilder("{\"t\":\"counttickets\",\"count\":" + get(n, CountOfTicketLootItems.class, "count") + ",\"entries\":["); boolean f = true;
      for (Object e : (List<?>) get(n, CountOfTicketLootItems.class, "items")) { if (!f) b.append(','); f = false; Class<?> ec = e.getClass();
        b.append("[" + get(e, ec, "tickets") + "," + node(get(e, ec, "loot")) + "]"); }
      return b.append("]}").toString(); }
    if (n instanceof RotationLootItem) { return "{\"t\":\"rotation\",\"items\":" + list((List<?>) get(n, RotationLootItem.class, "items")) + "}"; }
    if (n instanceof LootItemMultiplierIgnored) { return "{\"t\":\"nomult\",\"child\":" + node(get(n, LootItemMultiplierIgnored.class, "child")) + "}"; }
    if (n instanceof LootItem) {
      LootItem li = (LootItem) n; String id = (String) get(li, LootItem.class, "itemStringID"); itemIds.add(id);
      Probe p = new Probe(); Object amt = ((java.util.function.Function) get(li, LootItem.class, "amountSupplier")).apply(p);
      String amount = p.rec != null ? p.rec : "[\"const\"," + amt + "]";
      Object gnd = get(li, LootItem.class, "itemGNDData");
      String extra = ",\"split\":[" + get(li, LootItem.class, "minItemsPerStack") + "," + get(li, LootItem.class, "maxSplitStacks") + "],\"nomult\":" + get(li, LootItem.class, "preventLootMultiplier") + (gnd != null ? ",\"gnd\":" + q(gnd.toString()) : "");
      if (n instanceof ChanceLootItem) return "{\"t\":\"chanceitem\",\"chance\":" + ((ChanceLootItem) n).chance + ",\"id\":" + q(id) + ",\"amount\":" + amount + extra + "}";
      if (n instanceof ConditionLootItem) return "{\"t\":\"conditionitem\",\"id\":" + q(id) + ",\"amount\":" + amount + extra + "}";
      return "{\"t\":\"item\",\"cls\":" + q(c.getSimpleName()) + ",\"id\":" + q(id) + ",\"amount\":" + amount + extra + "}";
    }
    return "{\"t\":\"unknown\",\"cls\":" + q(c.getName()) + "}";
  }
  static String list(List<?> l) throws Exception { StringBuilder b = new StringBuilder("["); boolean f = true; for (Object o : l) { if (!f) b.append(','); f = false; b.append(node(o)); } return b.append("]").toString(); }
  static String tickets(Object t) throws Exception {
    List<?> l = (List<?>) get(t, ProtectedTicketSystemList.class, "list"); StringBuilder b = new StringBuilder("["); boolean f = true;
    for (Object e : l) { if (!f) b.append(','); f = false; Class<?> ec = e.getClass(); b.append("[" + get(e, TicketElement.class, "tickets") + "," + node(get(e, ec, "object")) + "]"); }
    return b.append("]").toString(); }
  public static void main(String[] a) throws Exception {
    NecesseMapGen.initGame();
    sb.append("{\"tables\":{");
    boolean first = true;
    for (Field f : necesse.inventory.lootTable.presets.BiomeOresLootTable.class.getDeclaredFields()) {
      if (!Modifier.isStatic(f.getModifiers()) || !LootItemInterface.class.isAssignableFrom(f.getType())) continue;
      f.setAccessible(true); Object v = f.get(null); if (v == null) continue;
      if (!first) sb.append(','); first = false; sb.append(q(f.getName())).append(':').append(node(v));
    }
    sb.append("},\"items\":{");
    first = true;
    for (String id : itemIds) {
      Item it = necesse.engine.registries.ItemRegistry.getItem(id); if (it == null) continue;
      if (!first) sb.append(','); first = false;
      InventoryItem def = it.getDefaultItem(null, 1);
      String kind = "plain";
      for (Class<?> k = it.getClass(); k != null; k = k.getSuperclass()) { try { k.getDeclaredMethod("getDefaultLootItem", GameRandom.class, int.class); kind = k.getSimpleName(); break; } catch (NoSuchMethodException e) {} }
      sb.append(q(id)).append(":{\"stack\":").append(it.getStackSize()).append(",\"loot\":").append(q(kind));
      sb.append(",\"tier\":").append(get(it, Item.class, "defaultLootTier"));
      if (it instanceof necesse.inventory.enchants.Enchantable) {
        // probe the ordered list used by getRandomEnchantment: answer nextInt(n) with k for k = 0..n-1
        StringBuilder e = new StringBuilder(); boolean ef = true; int n = -1;
        for (int k = 0; n < 0 || k < n; k++) {
          final int kk = k; final int[] bound = {-1};
          GameRandom pr = new GameRandom(1) { public int nextInt(int b) { bound[0] = b; return Math.min(kk, b - 1); } };
          int id2 = ((necesse.inventory.enchants.Enchantable) it).getRandomEnchantmentID(pr, def);
          if (n < 0) n = Math.max(bound[0], 0);
          if (!ef) e.append(','); ef = false; e.append(q(necesse.engine.registries.EnchantmentRegistry.getEnchantment(id2) == null ? "" : necesse.engine.registries.EnchantmentRegistry.getEnchantment(id2).getStringID()));
          if (n == 0) break;
        }
        sb.append(",\"enchantable\":").append(it.isEnchantable(def)).append(",\"enchants\":[").append(e).append("]");
      }
      sb.append('}');
    }
    sb.append("}}");
    try (Writer w = new FileWriter("ores.json")) { w.write(sb.toString()); }
    System.out.println("LOOTEXPORT items " + itemIds.size());
  }
}
