import necesse.gfx.res.*; import necesse.engine.modLoader.GameFileEntry; import java.io.*; import java.util.*;
public class ResDump { public static void main(String[] a) throws Exception {
  ResourceFolder rf = new ResourceFolder(new ArrayList<>(List.of(new GameFileEntry("resources/res.data", new File(a[0])))));
  File out = new File(a[1]); out.mkdirs(); int n = 0;
  try (PrintWriter pw = new PrintWriter(new File(a[1] + "/../all-files.txt"))) {
  for (Map.Entry<String, ResourceFile> e : rf.files.entrySet()) { String k = e.getKey(); pw.println(k);
    if (!k.endsWith(".png")) continue;
    byte[] b = e.getValue().loadBytes(true);
    try (FileOutputStream fo = new FileOutputStream(new File(out, k.replace('/', '_')))) { fo.write(b); } n++; } }
  System.out.println("wrote " + n);
} }
