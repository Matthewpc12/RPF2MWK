"""scripts/lite_mod.py on a synthetic RomFS (test_scene_res's BYML and SARC writers; no game data): the values per level (a factor on a float and on an integer,
+n on an integer), each group's level in a choice, a row's member filter, the first row winning for a word two rows reach, the pack's table, the raw zstd frame, the
launcher's LiteMod.java writing the same archive from that table (on the JVM), and the zips the command writes."""
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(REPO / 'scripts'))
import test_scene_res as t   # noqa: E402
import lite_mod   # noqa: E402
import scene_res as sr   # noqa: E402

ARCH = 'System/GymlArchive/general_format.Test.sarc.zs'
MODES = 'HandheldOneScreen|ConsoleOneScreen'
SRC = REPO / 'android/app/src/main/java/dev/nxnative/android'
JTEST = REPO / 'android/app/src/jvmtest/java/dev/nxnative/android/LiteModJvmTest.java'
def lod(ratio):
    w = t.BymlWriter(['LodShadow', 'LodMesh', 'RatioForPerformance', 'OffsetForPerformance', 'Num', 'HandheldOneScreen', 'ConsoleOneScreen', 'HandheldFourScreen'])
    def ratios(): return w.dict([('HandheldOneScreen', 0xD2, t.fbits(ratio)), ('ConsoleOneScreen', 0xD2, t.fbits(1.0)), ('HandheldFourScreen', 0xD2, t.fbits(10.0))])
    offs = w.dict([('HandheldOneScreen', 0xD1, 0), ('ConsoleOneScreen', 0xD1, 1)])
    mesh = w.dict([('RatioForPerformance', 0xC1, ratios()), ('OffsetForPerformance', 0xC1, offs), ('Num', 0xD1, 150)])
    return w.done(w.dict([('LodShadow', 0xC1, w.dict([('RatioForPerformance', 0xC1, ratios())])), ('LodMesh', 0xC1, mesh)]))


ROWS = [('lite_archive', ARCH),
        ('lite_cut', 'detail', 'LodInfo2GParam/(?!Driver_)', f'LodShadow/RatioForPerformance/{MODES}', '0.75', '0.5', '0.25', '0.1'),
        ('lite_cut', 'detail', 'LodInfo2GParam/', f'LodShadow/RatioForPerformance/{MODES}', '0.9', '0.8', '0.7', '0.6'),   # reaches Driver_ only: CmnObj's words are the first row's
        ('lite_cut', 'model', 'LodInfo2GParam/', f'LodMesh/RatioForPerformance/{MODES}', '0.6', '0.4', '0.2', '0.1'),
        ('lite_cut', 'model', 'LodInfo2GParam/CmnObj', f'LodMesh/OffsetForPerformance/{MODES}', '+0', '+1', '+2', '+3'),
        ('lite_cut', 'polygon', 'LodInfo2GParam/CmnObj', 'LodMesh/Num', '0.85', '0.7', '0.5', '0.3')]


def archive(root):
    s = t.sarc([('Gyml/LodInfo2GParam/CmnObj.bgyml', lod(0.75)), ('Gyml/LodInfo2GParam/Driver_Default.bgyml', lod(1.0)), ('Gyml/Other/X.bgyml', lod(1.0))])
    (root / ARCH).parent.mkdir(parents=True)
    (root / ARCH).write_bytes(t.zstd.compress(s))
    return s


def values(sarc, member, sec='LodShadow', key='RatioForPerformance/*'):
    m = {n: (a, b) for n, a, b in sr.sarc_members(sarc, 'x')}[member]
    b = sr.Byml(sarc[m[0]:m[1]], member)
    return [round(v, 4) for _, v in lite_mod.words(b, [sec] + key.split('/'), (0xD2, 0xD1))]


CMN, DRV = 'Gyml/LodInfo2GParam/CmnObj.bgyml', 'Gyml/LodInfo2GParam/Driver_Default.bgyml'


@unittest.skipUnless(t.zstd, 'no zstd module (Python 3.14 compression.zstd or backports.zstd)')
class LiteMod(unittest.TestCase):
    def test_plan_and_compose(self):
        with tempfile.TemporaryDirectory() as d:
            g = t.profile(d, ROWS); s = archive(Path(d))
            arch, cuts = lite_mod.rows(g)
            p = lite_mod.plan(s, arch, cuts)
            low = lite_mod.compose(s, p, {'detail': 'low'})
            self.assertEqual(len(low), len(s))
            self.assertEqual(values(low, CMN), [0.5, 10.0, 0.375])   # keys sorted: Console, HandheldFour (not on the path), HandheldOne
            self.assertEqual(values(low, DRV), [0.8, 10.0, 0.8])
            self.assertEqual(values(low, 'Gyml/Other/X.bgyml'), [1.0, 10.0, 1.0])
            self.assertEqual(values(low, CMN, 'LodMesh'), [1.0, 10.0, 0.75])   # model at the game's own
            mix = lite_mod.compose(s, p, {'model': 'ultra', 'polygon': 'low'})
            self.assertEqual(values(mix, CMN), [1.0, 10.0, 0.75])
            self.assertEqual(values(mix, CMN, 'LodMesh'), [0.2, 10.0, 0.15])
            self.assertEqual(values(mix, CMN, 'LodMesh', 'OffsetForPerformance/*'), [3, 2])   # +2 on 1 and 0
            self.assertEqual(values(mix, DRV, 'LodMesh', 'OffsetForPerformance/*'), [1, 0])   # the row's member filter
            self.assertEqual(values(mix, CMN, 'LodMesh', 'Num'), [105])   # 150 x 0.7
            ext = lite_mod.compose(s, p, {'detail': 'extreme', 'model': 'extreme'})   # Ultra performance: the fourth value
            self.assertEqual(values(ext, CMN), [0.1, 10.0, 0.075])
            self.assertEqual(values(ext, CMN, 'LodMesh', 'OffsetForPerformance/*'), [4, 3])
            self.assertEqual(lite_mod.compose(s, p, {}), s)
            one = [n for n in lite_mod.plan(s, arch, [('vfx', __import__('re').compile('CmnObj'), ['LodMesh', 'OffsetForPerformance', '*'], {lv: ('mul', 0.35) for lv in lite_mod.LEVELS})]) if n[5] == 1]
            self.assertEqual(struct.unpack('<i', one[0][2]['ultra'])[0], 1)   # an integer of 1 or more stays at least 1 (0 may mean no limit)
            self.assertEqual(lite_mod.nup.zstd().decompress(lite_mod.raw_frame(mix)), mix)
            big = bytes(range(256)) * 1200   # three raw blocks
            self.assertEqual(lite_mod.nup.zstd().decompress(lite_mod.raw_frame(big)), big)

    @unittest.skipUnless(shutil.which('javac') and shutil.which('java'), 'no JDK')
    def test_launcher_writes_the_same(self):
        with tempfile.TemporaryDirectory() as d:
            g = t.profile(d, ROWS); s = archive(Path(d))
            made = lite_mod.make(d, Path(d) / 'pack/lite', g)
            self.assertEqual(made, {'detail': 4, 'light': 0, 'grass': 0, 'model': 6, 'polygon': 1, 'far': 0, 'vfx': 0, 'racers': 0})
            arch, cuts = lite_mod.rows(g); p = lite_mod.plan(s, arch, cuts)
            cls = Path(d) / 'cls'
            subprocess.run(['javac', '-Xlint:all', '-Werror', '-encoding', 'UTF-8', '-d', str(cls), str(SRC / 'LiteMod.java'), str(JTEST)], check=True, capture_output=True, text=True)
            for choice in [{'detail': 'low'}, {'model': 'ultra', 'polygon': 'lite', 'detail': 'lite'}, {'model': 'extreme', 'detail': 'extreme'}]:
                levels = [choice.get(grp, '') for grp in lite_mod.GROUPS]
                out = Path(d) / 'out'
                for _ in range(2):   # the second time keeps the file (same choice and table)
                    r = subprocess.run(['java', '-cp', str(cls), 'dev.nxnative.android.LiteModJvmTest', str(Path(d) / 'pack/lite'), str(out)] + [x or '-' for x in levels], capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                frame = (out / ARCH).read_bytes()
                self.assertEqual(frame, lite_mod.raw_frame(lite_mod.compose(s, p, choice)), choice)

    def test_factor_out_of_range(self):
        with tempfile.TemporaryDirectory() as d:
            for bad in [('lite_cut', 'detail', 'X', 'A', '1.5', '0.5', '0.5', '0.5'), ('lite_cut', 'colour', 'X', 'A', '0.5', '0.5', '0.5', '0.5'), ('lite_cut', 'X', 'A', '0.5', '0.5', '0.5', '0.5'),
                        ('lite_cut', 'detail', 'X', 'A', '+0', '0.5', '0.5', '0.5'), ('lite_cut', 'detail', 'X', 'A', '+0', '+1', '+9', '+1'),
                        ('lite_cut', 'detail', 'X', 'A', '0.5', '0.5', '0.5')]:   # the last: three values, the fourth (extreme) missing
                with self.subTest(bad=bad), self.assertRaises(sr.Error): lite_mod.rows(t.profile(tempfile.mkdtemp(dir=d), [('lite_archive', ARCH), bad]))

    def test_command(self):
        with tempfile.TemporaryDirectory() as d:
            t.profile(d, ROWS); archive(Path(d) / 'romfs')
            env = dict(os.environ, DM_GAMES_DIR=d, DM_GAMES_FIRST='1')
            r = subprocess.run([sys.executable, str(REPO / 'scripts/lite_mod.py'), str(Path(d) / 'romfs'), str(Path(d) / 'out'), '--game', '0123456789ABCDEF'],
                               env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for lv in lite_mod.LEVELS:
                with zipfile.ZipFile(Path(d) / 'out' / f'0123456789ABCDEF-{lv}.zip') as zf: self.assertEqual(zf.namelist(), ['romfs/' + ARCH])
            r = subprocess.run([sys.executable, str(REPO / 'scripts/lite_mod.py'), str(Path(d) / 'romfs'), str(Path(d) / 'one'), '--game', '0123456789ABCDEF', '--model', 'low'],
                               env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((Path(d) / 'one' / ('0123456789ABCDEF-' + '-'.join('low' if g == 'model' else 'off' for g in lite_mod.GROUPS) + '.zip')).is_file())


if __name__ == '__main__':
    unittest.main()
