"""FFmpeg smoke test with only a test pattern and silence; no app recordings."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine.captions import write_fixed_english, FORMATS, SEPARATED_MARGIN, encode_hybrid, verify_fixed_captions
from engine.overlay_preview import overlay_preview, audio_hash, media_info, verify_selectable, selectable_inputs, write_overlay, upgrade_layout

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'FFmpeg required')
class PreviewTest(unittest.TestCase):
    def test_preview_from_band_layout(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            cues=[[0,1.5,'Layout test.'],[1.5,3,FORMATS]]
            write_fixed_english(cues,p,legacy_band=True)
            (p/'Clinamen-demo-en.srt').write_text(
                '1\n00:00:00,000 --> 00:00:01,500\nLayout test.\n\n'
                '2\n00:00:01,500 --> 00:00:03,000\n'+FORMATS+'\n')
            for lang in ('es','is','eu'):
                (p/f'Clinamen-demo-{lang}.srt').write_text((p/'Clinamen-demo-en.srt').read_text().replace('Layout test.',f'Track {lang}.'))
            src=p/'Clinamen-demo-hybrid.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=s=1280x980:r=8',
                '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','3',
                '-vf','scale=1920:854:force_original_aspect_ratio=decrease:force_divisible_by=2,'
                      'pad=1920:1080:(ow-iw)/2:0:color=0x1b2026,ass=fixed-en.ass',
                '-c:v','libx264','-preset','ultrafast','-c:a','aac',str(src)],cwd=p,check=True)
            final=overlay_preview(src)
            self.assertTrue(src.exists())
            self.assertEqual(audio_hash(src),audio_hash(final))
            self.assertEqual(media_info(final)['channels'],2)
            with self.assertRaisesRegex(ValueError,'already exists'):
                overlay_preview(src)
            selectable=overlay_preview(src,selectable=True)
            self.assertEqual(audio_hash(src),audio_hash(selectable))
            verify_selectable(selectable,selectable_inputs(src,'Clinamen-demo','en',3))
            # Selectable and burned previews must coexist and have different pixels.
            def frame(path):
                return subprocess.check_output(['ffmpeg','-v','error','-ss','0.8','-i',str(path),'-map','0:v:0','-frames:v','1','-f','md5','-'])
            self.assertNotEqual(frame(final),frame(selectable))
            separated=overlay_preview(src,separated=True)
            self.assertEqual(audio_hash(src),audio_hash(separated))
            self.assertNotEqual(frame(final),frame(separated))
            self.assertNotEqual(frame(selectable),frame(separated))
            write_overlay(cues,p,separated=True)
            self.assertIn(f',80,80,{SEPARATED_MARGIN},1', (p/'fixed-en.ass').read_text())
            (p/'YouTube.txt').write_text('Test title\n\nTest description\n')
            (p/'upload-receipt.json').write_text('old receipt')
            dest=upgrade_layout(src,p/'upgraded')
            self.assertEqual(audio_hash(src),audio_hash(dest/src.name))
            self.assertTrue((dest/'thumbnail-preview.jpg').is_file())
            self.assertTrue((dest/'diagnostics'/'landscape-layout.json').is_file())
            self.assertFalse((dest/'upload-receipt.json').exists())
            self.assertEqual((p/'upload-receipt.json').read_text(),'old receipt')
            with self.assertRaisesRegex(ValueError,'already exists'):
                upgrade_layout(src,dest)
            with self.assertRaisesRegex(ValueError,'already exists'):
                overlay_preview(src,selectable=True)

    def test_fresh_landscape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);src=p/'capture.mkv';final=p/'demo.mp4'
            # Non-musical calibration tone and picture, not an instrument recording.
            subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc2=s=1280x980:r=12',
                '-f','lavfi','-i','sine=frequency=440:sample_rate=48000', '-t','6',
                '-c:v','libx264','-preset','ultrafast','-ac','2','-c:a','pcm_s16le',str(src)],check=True)
            cues=[[0,3,'A test caption.'],[3,6,FORMATS]]
            encode_hybrid(src,final,cues)
            self.assertEqual(media_info(final)['channels'],2)
            # A bright test picture without burnt-in captions must not pass.
            clean=p/'clean.mp4'
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(src),'-vf','scale=1920:1080',
                '-c:v','libx264','-preset','ultrafast','-an',str(clean)],check=True)
            with self.assertRaisesRegex(RuntimeError,'not visible'):verify_fixed_captions(clean,cues)

if __name__=='__main__':
    unittest.main()
