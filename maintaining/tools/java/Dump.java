import java.lang.reflect.*; import java.util.*; import java.io.*;
import necesse.engine.world.biomeGenerator.*; import necesse.engine.world.biomeGenerator.layers.*;
public class Dump {
  static Object sf(Class<?> c, String n) throws Exception { Field f = c.getDeclaredField(n); f.setAccessible(true); return f.get(null); }
  static Object ff(Object o, String n) throws Exception { Class<?> c = o.getClass(); while (c != null) { try { Field f = c.getDeclaredField(n); f.setAccessible(true); return f.get(o); } catch (NoSuchFieldException e) { c = c.getSuperclass(); } } throw new NoSuchFieldException(n); }
  public static void main(String[] a) throws Exception {
    necesse.engine.registries.BiomeRegistry.instance.registerCore(); necesse.engine.registries.BiomeRegistry.instance.closeRegistry();
    StringBuilder js = new StringBuilder("{\n");
    int[] primes = (int[]) sf(necesse.engine.util.GameRandom.class, "primes");
    js.append("\"primes\":").append(Arrays.toString(primes)).append(",\n");
    int[] perm = (int[]) sf(necesse.engine.GameRandomNoise.class, "permutations");
    js.append("\"perm\":").append(Arrays.toString(perm)).append(",\n");
    js.append("\"permBits\":").append(sf(necesse.engine.GameRandomNoise.class, "permutationLengthBits")).append(",\n");
    Object[] vec = (Object[]) sf(necesse.engine.GameRandomNoise.class, "vectors");
    js.append("\"vectors\":[");
    for (int i = 0; i < vec.length; i++) { Object v = vec[i]; js.append(i>0?",":"").append("[").append(ff(v,"x")).append(",").append(ff(v,"y")).append(",").append(ff(v,"z")).append("]"); }
    js.append("],\n");
    // biome weights in ticket order
    Object tl = sf(necesse.engine.registries.BiomeRegistry.class, "biomeWeights");
    List<?> list = (List<?>) ff(tl, "list");
    js.append("\"biomeTickets\":[");
    for (int i = 0; i < list.size(); i++) { Object t = list.get(i); necesse.level.maps.biomes.Biome b = (necesse.level.maps.biomes.Biome) ff(t, "object");
      js.append(i>0?",":"").append("[").append(b.getID()).append(",").append(ff(t,"tickets")).append(",").append(ff(t,"startTicket")).append(",").append(ff(t,"endTicket")).append("]"); }
    js.append("],\n\"biomeIDs\":{");
    String[] names = {"forest","plains","desert","swamp","snow"}; for (int i=0;i<names.length;i++) js.append(i>0?",":"").append("\"").append(names[i]).append("\":").append(necesse.engine.registries.BiomeRegistry.getBiome(names[i]).getID());
    js.append("},\n\"range4\":[");
    boolean first = true; for (java.awt.Point p : new necesse.engine.GameTileRange(4).getValidTiles(0, 0)) { js.append(first?"":",").append("[").append(p.x).append(",").append(p.y).append("]"); first = false; }
    js.append("]\n}\n");
    try (Writer w = new FileWriter("../port/constants.json")) { w.write(js.toString()); }
    System.out.println("constants written");

    // reference values: per seed, per layer, over a sample of points
    String[] seeds = a;
    Random r = new Random(1234);
    int N = 3000; int[][] pts = new int[N][2];
    for (int i = 0; i < N; i++) { int span = i < 1000 ? 300 : i < 2000 ? 5000 : 200000; pts[i][0] = r.nextInt(2*span) - span; pts[i][1] = r.nextInt(2*span) - span; }
    StringBuilder ref = new StringBuilder("{\"points\":"); ref.append(Arrays.deepToString(pts)).append(",\"seeds\":{");
    for (int si = 0; si < seeds.length; si++) {
      int seed = seeds[si].hashCode();
      BiomeGeneratorStack s = new BiomeGeneratorStack(seed);
      ref.append(si>0?",":"").append("\"").append(seeds[si]).append("\":{\"seedInt\":").append(seed).append(",\"layers\":[");
      for (int li = 0; li < s.getStackSize(); li++) { GeneratorLayer L = s.getLayer(li);
        ref.append(li>0?",":"").append("{\"name\":\"").append(L.getClass().getSimpleName()).append("\",\"seed\":").append(L.layerSeed).append(",\"v\":[");
        for (int i = 0; i < N; i++) ref.append(i>0?",":"").append(L.get(pts[i][0], pts[i][1]));
        ref.append("]}"); }
      ref.append("],\"water\":["); for (int li=0; li<3; li++) { GeneratorStack wb = (GeneratorStack) ff(s, "waterBranch"); GeneratorLayer L = wb.getLayer(li);
        ref.append(li>0?",":"").append("{\"name\":\"").append(L.getClass().getSimpleName()).append("\",\"v\":[");
        for (int i = 0; i < N; i++) ref.append(i>0?",":"").append(L.get(pts[i][0], pts[i][1]));
        ref.append("]}"); }
      ref.append("],\"stackScaleLazy\":").append(((GeneratorLayer) ff(s,"lazyBiomeIDLayer")).getStackScale()).append("}");
    }
    ref.append("}}");
    try (Writer w = new FileWriter("../port/reference.json")) { w.write(ref.toString()); }
    System.out.println("reference written");
  }
}
