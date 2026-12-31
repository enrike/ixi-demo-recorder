from pathlib import Path
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from audit_subtitles import discover
from prepare_publication import latest_run, prepare
from engine.captions import LANGUAGES


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg required')
class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.video = self.root / 'fixture.mp4'
        subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                        'color=white:s=1920x1080:r=1:d=4', '-f', 'lavfi',
                        '-i', 'anullsrc=r=48000:cl=stereo', '-t', '4',
                        '-c:v', 'libx264', '-threads', '1', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', str(self.video)], check=True)
        self.thumb = self.root / 'fixture.jpg'
        subprocess.run(['ffmpeg','-v','error','-i',str(self.video),'-frames:v','1',
                        '-threads','1',str(self.thumb)],check=True)

    def run_folder(self, stamp, text='Cue', missing=None):
        folder = self.root / 'ixilang' / stamp
        folder.mkdir(parents=True)
        shutil.copy2(self.video, folder / 'ixi lang-demo-hybrid.mp4')
        shutil.copy2(self.thumb, folder / 'thumbnail-preview.jpg')
        (folder / 'YouTube.txt').write_text('Title\nDescription\n')
        for lang in LANGUAGES:
            if lang != missing:
                (folder / f'ixi lang-demo-{lang}.srt').write_text(
                    f'1\n00:00:00,000 --> 00:00:03,000\n{text} {lang}\n')
        (folder / 'diagnostics').mkdir()
        (folder / 'diagnostics' / 'not-for-upload.txt').write_text('Private diagnostics')
        return folder

    def test_latest_replaces_whole_package_and_preserves_originals(self):
        first = self.run_folder('20261228-070000', 'Old')
        second = self.run_folder('20261228-080000', 'New')
        dest = prepare('ixilang', first, self.root)
        self.assertIn('Old', (dest / 'ixi lang-demo-en.srt').read_text())
        self.assertEqual(latest_run(self.root, 'ixilang'), second)
        self.assertEqual(prepare('ixilang', second, self.root), dest)
        manifest = json.loads((dest / 'render.json').read_text())
        self.assertEqual(manifest['source'], str(second))
        self.assertEqual(len(manifest['sha256']), 7)
        self.assertEqual(len(list(dest.iterdir())), 8)
        for file in manifest['sha256']:
            self.assertEqual((dest / file).read_bytes(), (second / file).read_bytes())
        self.assertIn('Old', (first / 'ixi lang-demo-en.srt').read_text())
        self.assertNotIn('publication', discover(self.root))

    def test_incomplete_or_misaligned_run_never_replaces_valid_package(self):
        first = self.run_folder('20261228-070000')
        dest = prepare('ixilang', first, self.root)
        manifest = (dest / 'render.json').read_bytes()
        latest = self.run_folder('20261228-080000', missing='es')
        self.assertEqual(latest_run(self.root, 'ixilang'), latest)
        with self.assertRaises(ValueError):
            prepare('ixilang', latest, self.root)
        (latest / 'ixi lang-demo-es.srt').write_text('1\n00:00:01,000 --> 00:00:03,000\nOther\n')
        with self.assertRaisesRegex(ValueError, 'timing differs'):
            prepare('ixilang', latest, self.root)
        self.assertEqual((dest / 'render.json').read_bytes(), manifest)

    def test_unmanaged_folder_is_not_replaced(self):
        source = self.run_folder('20261228-070000')
        dest = self.root / 'publication' / 'ixilang'
        dest.mkdir(parents=True)
        (dest / 'my-file.txt').write_text('Keep me')
        with self.assertRaises(ValueError):
            prepare('ixilang', source, self.root)
        self.assertEqual((dest / 'my-file.txt').read_text(), 'Keep me')


if __name__ == '__main__':
    unittest.main()
