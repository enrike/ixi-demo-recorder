"""Offline regression: a silent initial region and resonance after 24 seconds."""
import math
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from engine.history_soundtrack import attach_history_soundtrack,choose_outro_offset
from engine.captions import media_duration

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class HistorySoundtrackTests(unittest.TestCase):
    def test_find_late_resonance(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);raw=p/'raw.mkv';sound=p/'ambient.wav';dest=p/'mux.mkv'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=320x240:r=8',
                '-t','12','-c:v','libx264',str(raw)],check=True)
            # A calibration tone, not music: 34 seconds of silence then resonance.
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:sample_rate=48000',
                '-t','44','-af',"volume='if(lt(t,34),0,1)':eval=frame",
                '-ac','2','-c:a','pcm_s16le',str(sound)],check=True)
            report=attach_history_soundtrack(raw,sound,dest,p)
            self.assertGreater(report['offset_seconds'],24)
            self.assertGreater(report['outro_dbfs'],-54)
            self.assertGreater(report['last_two_seconds_dbfs'],-55)
            self.assertAlmostEqual(media_duration(raw),media_duration(dest),delta=.5)
            self.assertTrue(raw.exists())
            with self.assertRaisesRegex(ValueError,'overwrite'):attach_history_soundtrack(raw,sound,dest,p)

    def test_silence_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'silent.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
                '-t','20','-c:a','pcm_s16le',str(path)],check=True)
            with self.assertRaisesRegex(RuntimeError,'No audible'):
                choose_outro_offset(path,10,9)

if __name__=='__main__':unittest.main()
