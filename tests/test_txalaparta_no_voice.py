"""Offline regression: exact original video + separate real-audio source, no voice synthesis."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from apps.txalaparta import TxalapartaRecorder
from engine.captions import LANGUAGES, INSTRUMENT_LAYOUT, NARRATED_LAYOUT, read_srt
from engine.narration import video_hash
from engine.txalaparta_no_voice import convert, stream_hash, VIDEO, PREFIX
from engine.history_montage import latest_demo
from prepare_publication import prepare

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'ffmpeg required')
class TxalapartaNoVoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/'txalaparta'/'20261228-200312'
        self.diag=self.source/'diagnostics';self.diag.mkdir(parents=True)
        self.video=self.source/VIDEO
        self.stem=self.diag/'app-audio.m4a'
        # Distinct diagnostic calibration signals, never a music generation task.
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=gray:s=1920x1080:r=2:d=4',
                        '-f','lavfi','-i','sine=frequency=600:sample_rate=48000:d=4',
                        '-c:v','libx264','-threads','1','-ac','2','-c:a','aac',str(self.video)],check=True)
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=240:sample_rate=48000:d=4',
                        '-ac','2','-c:a','aac',str(self.stem)],check=True)
        subprocess.run(['ffmpeg','-v','error','-i',str(self.video),'-frames:v','1','-threads','1',
                        str(self.source/'thumbnail-preview.jpg')],check=True)
        (self.diag/'landscape-layout.json').write_text(json.dumps({'layout':NARRATED_LAYOUT}))
        (self.diag/'browser-viewport.json').write_text(json.dumps({'width':390,'height':844,'touch':1}))
        (self.diag/'scene-audio.json').write_text(json.dumps([
            {'start':0,'end':2,'caption':'First'}, {'start':2,'end':4,'caption':'Second'}]))
        for lang in LANGUAGES:
            suffix='' if lang=='en' else ' '+lang
            (self.source/f'{PREFIX}-{lang}.srt').write_text(
                f'1\n00:00:00,120 --> 00:00:01,000\nFirst{suffix}\n\n'
                f'2\n00:00:02,120 --> 00:00:03,000\nSecond{suffix}\n')
        (self.source/'YouTube.txt').write_text('Txalaparta\n\nDescription\nBasque narration: old voice\nSuggested visibility: Unlisted\n')

    def test_remux_uses_only_original_stereo_and_synchronizes_four_tracks(self):
        dest=convert(self.root)
        self.assertNotEqual(dest,self.source)
        self.assertEqual(video_hash(dest/VIDEO),video_hash(self.video))
        self.assertEqual(stream_hash(dest/VIDEO),stream_hash(self.stem))
        self.assertNotEqual(stream_hash(dest/VIDEO),stream_hash(self.video))
        for lang in LANGUAGES:
            old=read_srt(self.source/f'{PREFIX}-{lang}.srt')
            new=read_srt(dest/f'{PREFIX}-{lang}.srt')
            self.assertEqual([x[2] for x in new],[x[2] for x in old])
            self.assertEqual([x[:2] for x in new],[[0,2],[2,4]])
        self.assertNotIn('old voice',(dest/'YouTube.txt').read_text())
        self.assertIn('old voice',(self.source/'YouTube.txt').read_text())
        self.assertEqual(json.loads((dest/'diagnostics/landscape-layout.json').read_text())['layout'],INSTRUMENT_LAYOUT)
        self.assertEqual(convert(self.root),dest)
        package=prepare('txalaparta',dest,self.root)
        self.assertEqual(stream_hash(package/VIDEO),stream_hash(self.stem))
        with patch('engine.history_montage.probe',return_value={'streams':[
                {'codec_type':'video','width':1920,'height':1080},
                {'codec_type':'audio','channels':2}], 'format':{'duration':40}}), \
             patch('engine.history_montage.audible_interior',return_value=True):
            self.assertEqual(latest_demo(self.root,'txalaparta')[0],dest/VIDEO)

    def test_missing_original_sound_refuses_conversion(self):
        self.stem.unlink()
        with self.assertRaisesRegex(ValueError,'Record Txalaparta again'):
            convert(self.root)
        self.assertEqual(list((self.root/'txalaparta').iterdir()),[self.source])

    def test_fresh_finish_uses_clean_encoding_and_full_scene_cues(self):
        from engine.captions import INTRO
        from apps.txalaparta import C12
        run=self.root/'fresh'
        run.mkdir()
        rec=TxalapartaRecorder.__new__(TxalapartaRecorder)
        rec.folder=run
        rec.diagnostic=run/'diagnostics';rec.diagnostic.mkdir()
        rec.prefix=PREFIX
        rec.raw=rec.diagnostic/'test-raw.mkv'
        rec.cues=[[0,10,INTRO],[10,64,C12]]
        rec.cap=None
        # A long-enough synthetic media fixture to exercise the actual final
        # validation, metadata, SRT and clean-stem paths without a live GUI.
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=gray:s=320x240:r=2:d=64',
                        '-f','lavfi','-i','sine=frequency=240:sample_rate=48000:d=64',
                        '-c:v','libx264','-threads','1','-ac','2','-c:a','pcm_s16le',str(rec.raw)],check=True)
        with patch.object(rec,'close_capture'), \
             patch('engine.recorder.standard_synth',side_effect=AssertionError('unexpected TTS')), \
             patch('engine.recorder.narrate',side_effect=AssertionError('unexpected narration')):
            rec.finish(keep_raw=True)
        self.assertEqual(stream_hash(run/VIDEO),stream_hash(rec.diagnostic/'app-audio.m4a'))
        self.assertEqual(read_srt(run/f'{PREFIX}-en.srt'),rec.cues)
        self.assertFalse((rec.diagnostic/'narration.json').exists())
        self.assertEqual(json.loads((rec.diagnostic/'landscape-layout.json').read_text())['layout'],INSTRUMENT_LAYOUT)

    def test_production_no_tts_and_other_profiles_unchanged(self):
        rec=TxalapartaRecorder.__new__(TxalapartaRecorder)
        with patch('engine.recorder.standard_synth',side_effect=AssertionError('unexpected TTS')):
            rec.prepare_narration()
        self.assertFalse(rec.voiceover)
        from apps.fishtank import FishTankRecorder
        self.assertTrue(FishTankRecorder.voiceover)

if __name__=='__main__':
    unittest.main()
