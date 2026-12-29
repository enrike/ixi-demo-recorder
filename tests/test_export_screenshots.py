import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import zipfile

from export_screenshots import PLANS, NAMES, collect, png_size


@unittest.skipUnless(shutil.which('convert'), 'ImageMagick unavailable')
class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_folder(self, app, portrait=False, name='20261229-100000', geometry=None, scenes=None):
        folder = self.root / ('vertical' if portrait else '') / app / name
        diag = folder / 'diagnostics'
        diag.mkdir(parents=True)
        (folder / (NAMES[app]+('-vertical.mp4' if portrait else '-demo-hybrid.mp4'))).touch()
        for i, scene in enumerate(scenes or PLANS[app][int(portrait)]):
            subprocess.run(['convert', '-size', '120x90', f'xc:rgb({30+i*30},100,170)',
                            str(diag/(scene+'.png'))], check=True)
        if geometry:
            (diag/'capture-geometry.json').write_text(json.dumps({'rect': geometry}))
        (folder/'thumbnail-preview.jpg').write_bytes(b'not an original screenshot')
        return diag

    def test_zip_original_bytes_and_measured_crop(self):
        native = self.run_folder('lauki')
        self.run_folder('txalaparta', True, geometry=[15, 5, 80, 80])
        out = self.root/'screenshots.zip'
        report = collect(self.root, out, ['lauki', 'txalaparta', 'slicer'])
        self.assertEqual(report['missing'], ['slicer'])
        with zipfile.ZipFile(out) as z:
            self.assertEqual(len(z.namelist()), 9)
            self.assertEqual(z.read('lauki/01-space.png'), (native/'04-space.png').read_bytes())
            self.assertEqual(png_size(z.read('txalaparta/01-score.png')), (80,80))
            self.assertIsNone(z.testzip())
        with self.assertRaises(FileExistsError):
            collect(self.root, out, ['lauki'])

    def test_completed_runs_only_and_curated_fallback(self):
        self.run_folder('slicer', False, scenes=['05-white'])
        failed = self.root/'slicer'/'newest'/'diagnostics'
        failed.mkdir(parents=True)
        for scene in PLANS['slicer'][0]:
            (failed/(scene+'.png')).touch()
        report = collect(self.root, self.root/'out.zip', ['slicer'])
        self.assertEqual(len(report['apps']['slicer']['images']), 1)

    def test_mobile_calibration_and_no_empty_archive(self):
        diag = self.run_folder('txalaparta')
        (diag/'mobile-capture.json').write_text(json.dumps({'screen':[120,90], 'viewport':[60,70], 'origin':[12,10]}))
        out = self.root/'out.zip'
        collect(self.root, out, ['txalaparta'])
        with zipfile.ZipFile(out) as z:
            self.assertEqual(png_size(z.read('txalaparta/01-score.png')), (60,70))
        with self.assertRaises(ValueError):
            collect(self.root, self.root/'empty.zip', ['clinamen'])
        self.assertFalse((self.root/'empty.zip').exists())


if __name__ == '__main__':
    unittest.main()
