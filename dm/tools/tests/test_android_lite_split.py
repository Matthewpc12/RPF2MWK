"""Prefs.liteSplit (RPF2MWK 1.0.5): once per game, an existing Graphics detail level is copied to the new light and grass groups, never over a level the player set.
Prefs.java needs most of the launcher, so the method is lifted out of its source and compiled with stand-ins for Context and SharedPreferences. Skipped without a JDK."""
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
PREFS = REPO / 'android/app/src/main/java/dev/nxnative/android/Prefs.java'
STUBS = {
    'android/content/Context.java': 'package android.content;\npublic class Context {}\n',
    'android/content/SharedPreferences.java': '''package android.content;
public interface SharedPreferences {
  boolean getBoolean(String k, boolean d); String getString(String k, String d); boolean contains(String k); Editor edit();
  interface Editor { Editor putBoolean(String k, boolean v); Editor putString(String k, String v); boolean commit(); }
}
''',
}
HARNESS = '''package t;
import android.content.Context;
import android.content.SharedPreferences;
import java.util.HashMap;
import java.util.Map;
public final class Prefs {
  static final Map<String, Object> M = new HashMap<>();
  static String gameKey(String key, String titleId) { return key + "@" + titleId; }
  static SharedPreferences of(Context c) { return new SharedPreferences() {
    public boolean getBoolean(String k, boolean d) { return (Boolean) M.getOrDefault(k, d); }
    public String getString(String k, String d) { return (String) M.getOrDefault(k, d); }
    public boolean contains(String k) { return M.containsKey(k); }
    public Editor edit() { Map<String, Object> e = new HashMap<>(); return new Editor() {
      public Editor putBoolean(String k, boolean v) { e.put(k, v); return this; }
      public Editor putString(String k, String v) { e.put(k, v); return this; }
      public boolean commit() { M.putAll(e); return true; }
    }; } }; }
  static void check(boolean ok, String what) { if (!ok) throw new AssertionError(what); }
  static Object at(String g) { return M.get("lite_" + g + "@A"); }
  public static void main(String[] a) {
    M.put("lite_detail@A", "low"); M.put("lite_grass@A", "lite");
    liteSplit(null, "A");
    check("low".equals(at("light")), "light takes detail's level");
    check("lite".equals(at("grass")), "a level the player set stays");
    M.put("lite_detail@A", "extreme"); M.remove("lite_light@A");
    liteSplit(null, "A");
    check(at("light") == null, "only once per game");
    liteSplit(null, "B");
    check(M.get("lite_light@B") == null && Boolean.TRUE.equals(M.get("lite_split9@B")), "no detail level: nothing copied, still done");
    System.out.println("ok");
  }
%s
}
'''


@unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'no JDK')
class LiteSplit(unittest.TestCase):
    def test_lite_split(self):
        m = re.search(r'\n(    private static void liteSplit\(.*?\n    }\n)', PREFS.read_text(encoding='utf-8'), re.S)
        self.assertIsNotNone(m, 'Prefs.liteSplit not found')
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            for rel, text in {**STUBS, 't/Prefs.java': HARNESS % m.group(1)}.items():
                p = t / 'src' / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
            r = subprocess.run(['javac', '-encoding', 'UTF-8', '-d', str(t / 'classes'), *map(str, (t / 'src').rglob('*.java'))], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            r = subprocess.run(['java', '-cp', str(t / 'classes'), 't.Prefs'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(r.stdout.strip(), 'ok')


if __name__ == '__main__':
    unittest.main()
