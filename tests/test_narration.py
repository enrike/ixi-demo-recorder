"""Offline timing and FFmpeg tests with a dummy calibration signal, not Piper speech."""
import math
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import struct
import wave
from engine.narration import make_narration, narrate, video_hash, probe, speech_text, PreparedSpeech
from engine.captions import encode_narrated_picture, write_fixed_english, closing_url_cues, END_URL, HISTORY_URL_MARGIN, SEPARATED_MARGIN

def dummy(text,path):
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,16000,0,'NONE','not compressed'))
        out.writeframes(b''.join(struct.pack('<h',int(3500*math.sin(2*math.pi*400*i/16000))) for i in range(12000)))

@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg required')
class NarrationTests(unittest.TestCase):
    def test_wav_spoken_as_wave(self):
        self.assertEqual(speech_text('Rec WAV records a WAV file.'),'reck wave records a wave file.')
        self.assertEqual(speech_text('Rec WAV','eu'),'Rec WAV')
        self.assertEqual(speech_text('waveform WAVs'), 'waveform WAVs')

    def test_timing(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'voice.wav'
            events=make_narration([[0,2,'First.'],[2.2,5,'Second.']],5,dummy,p)
            self.assertAlmostEqual(events[0]['start'],.12,places=3)
            self.assertLess(events[0]['end'],2)
            self.assertAlmostEqual(events[1]['start'],2.32,places=3)
            with wave.open(str(p)) as w:self.assertEqual(w.getnframes(),5*48000)
            self.assertEqual(speech_text('macOS and VST3'), 'Mac O S and V S T three')
            self.assertEqual(speech_text('Enrike Hurtado'), 'En-dee-keh Hurtado')
            self.assertEqual(speech_text('Enrike Hurtado','eu'), 'Enrike Hurtado')
            with self.assertRaisesRegex(ValueError,'cannot fit'):
                make_narration([[0,.55,'Long.']],5,dummy,p)

    def test_prepared_clips_and_url_only_render(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);raw=p/'raw.mkv';clean=p/'picture.mp4';srt=p/'test-en.srt';dst=p/'voice.mp4'
            prepared=PreparedSpeech(dummy,p/'speech','en')
            self.assertAlmostEqual(prepared.prepare('First.'),.75)
            self.assertEqual(prepared.prepare('First.'),.75)
            self.assertEqual(len(prepared.clips),1)
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=1280x980:r=12',
                '-f','lavfi','-i','sine=frequency=240:sample_rate=48000','-t','8','-ac','2',
                '-c:v','libx264','-preset','ultrafast','-c:a','pcm_s16le',str(raw)],check=True)
            encode_narrated_picture(raw,clean,url_margin=HISTORY_URL_MARGIN)
            write_fixed_english(closing_url_cues(8),p)
            ass=(p/'fixed-en.ass').read_text()
            self.assertIn(END_URL,ass)
            self.assertEqual(sum(l.startswith('Dialogue:') for l in ass.splitlines()),1)
            self.assertIn(f',{SEPARATED_MARGIN},1',ass)
            write_fixed_english(closing_url_cues(8),p,margin=HISTORY_URL_MARGIN)
            self.assertIn(f',{HISTORY_URL_MARGIN},1',(p/'fixed-en.ass').read_text())
            # Before the closing URL the gray picture has no white subtitle pixels.
            frame=subprocess.check_output(['ffmpeg','-v','error','-ss','1','-i',str(clean),
                '-frames:v','1','-vf','format=gray','-f','rawvideo','-'])
            self.assertLess(sum(v>220 for v in frame),50)
            prepared.prepare('Second.')
            srt.write_text('1\n00:00:00,000 --> 00:00:03,000\nFirst.\n\n2\n00:00:03,000 --> 00:00:08,000\nSecond.\n')
            events=narrate(clean,srt,dst,prepared,preview=False)
            self.assertEqual(len(events),2)
            self.assertEqual(video_hash(clean),video_hash(dst))

    def test_music_free_history_base_discards_all_original_audio(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);raw=p/'website.mkv';clean=p/'silent.mp4';srt=p/'history-en.srt';dst=p/'voice.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=1024x600:r=12',
                '-f','lavfi','-i','sine=frequency=240:sample_rate=48000','-t','8','-ac','2',
                '-c:v','libx264','-preset','ultrafast','-c:a','pcm_s16le',str(raw)],check=True)
            encode_narrated_picture(raw,clean,url_margin=HISTORY_URL_MARGIN,silent_audio=True)
            def audio(path,offset,duration):
                return subprocess.check_output(['ffmpeg','-v','error','-ss',str(offset),'-i',str(path),
                    '-t',str(duration),'-map','0:a:0','-f','s16le','-'])
            self.assertTrue(audio(clean,0,8))
            self.assertFalse(any(audio(clean,0,8)))
            self.assertEqual(next(x for x in probe(clean)['streams'] if x['codec_type']=='audio')['channels'],2)
            srt.write_text('1\n00:00:00,000 --> 00:00:03,000\nFirst.\n\n2\n00:00:03,000 --> 00:00:08,000\nSecond.\n')
            narrate(clean,srt,dst,dummy,preview=False)
            self.assertTrue(any(audio(dst,.3,.2)))
            self.assertFalse(any(audio(dst,5,1)))
            self.assertEqual(video_hash(clean),video_hash(dst))

    def test_preview_copies_image(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);src=p/'Clinamen-demo-hybrid.mp4';srt=p/'Clinamen-demo-en.srt';dst=p/'voice.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=gray:s=1920x1080:r=12',
                '-f','lavfi','-i','sine=frequency=240:sample_rate=48000','-t','5','-ac','2',
                '-c:v','libx264','-preset','ultrafast','-c:a','aac',str(src)],check=True)
            srt.write_text('1\n00:00:00,000 --> 00:00:02,000\nFirst.\n\n2\n00:00:02,200 --> 00:00:05,000\nSecond.\n')
            events=narrate(src,srt,dst,dummy)
            self.assertEqual(len(events),2)
            self.assertEqual(video_hash(src),video_hash(dst))
            self.assertEqual(next(s for s in probe(dst)['streams'] if s['codec_type']=='audio')['channels'],2)
            with self.assertRaisesRegex(ValueError,'overwrite'):narrate(src,srt,dst,dummy)

if __name__=='__main__':unittest.main()
