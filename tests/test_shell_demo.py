import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from apps.shell_demo import ShellDemo
from engine.shell_demo import read_script,rows,render,load_capture,checked_name
from engine.captions import read_srt,media_duration
from engine.util import run
from prepare_publication import prepare

class ShellDemoTest(unittest.TestCase):
    def test_storyboard_name_and_languages(self):
        take=object.__new__(ShellDemo)
        take.public_name='Tangle'
        steps=read_script(take.public_name)
        self.assertEqual(sum(s['seconds'] for s in steps),125)
        self.assertEqual(len(take.scene_actions()),8)
        self.assertEqual([s['text'] for s in steps[-2:]],[None,None])
        self.assertEqual([r[0] for r in rows('Tangle')],[a[0] for a in take.scene_actions()])
        self.assertTrue(all('Tangle' in t for t in rows('Tangle')[1]))
        self.assertTrue(all('SHELL' not in t for r in rows('Tangle') for t in r))
        self.assertEqual(rows('WIRESAMPLER')[0],rows('Tangle')[0])
        self.assertIn('WIRESAMPLER',read_script()[1]['text'][0])
        self.assertTrue(take.matches_native_client('WireSampler:in_1'))
        self.assertTrue(take.matches_native_client('WIRE SAMPLER:out_1'))
        self.assertFalse(take.matches_native_client('ixiShellInput:out_1'))
        from engine.narration import speech_text
        self.assertEqual(speech_text('WIRESAMPLER is a live sampler.'),'wire sampler is a live sampler.')
        with self.assertRaises(ValueError):checked_name("invalid' :text")

    def test_sample_during_intro_and_resampling_order(self):
        take=object.__new__(ShellDemo)
        take.gate=Mock();take.hold=Mock();take.ctrl=Mock()
        take.elapsed=Mock(side_effect=[2,2])
        take.intro_seconds=6
        take.capture_intro()
        take.gate.touch.assert_called_once()
        take.ctrl.assert_called_once_with('sampling')
        self.assertEqual(take.input_started,2)
        calls=[]
        for name in ('protect','output_source','sample','stop_sample','new_loop'):
            setattr(take,name,lambda name=name:calls.append(name))
        take.resample()
        self.assertEqual(calls,['protect','output_source','sample','stop_sample','new_loop'])

    def test_real_render_and_publication(self):
        # Non-musical test tones exercise the media pipeline only; not a
        # substitute for native app sound in production.
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);folder=root/'wiresampler'/'test';diag=folder/'diagnostics';diag.mkdir(parents=True)
            source=diag/'demo-source.mkv'
            run('ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i','color=gray:s=320x240:r=30:d=30',
                '-f','lavfi','-i','sine=frequency=997:sample_rate=48000:duration=30',
                '-c:v','libx264','-pix_fmt','yuv420p','-c:a','pcm_s16le','-ac','2',source)
            name='Tangle';script=rows(name)
            cues=[[i*1.25,(i+1)*1.25,row[0]] for i,row in enumerate(script)]
            (diag/'demo-cues.json').write_text(json.dumps({'app':'wiresampler','source':'native-wiresampler-demo',
                'name':name,'duration':media_duration(source),'scenes':cues}))
            voices=diag/'prepared-voice';voices.mkdir()
            clip=voices/'000.wav'
            run('ffmpeg','-nostdin','-v','error','-y','-f','lavfi','-i',
                'sine=frequency=431:sample_rate=48000:duration=0.3',clip)
            (diag/'prepared-voice.json').write_text(json.dumps({'language':'en','credit':'test',
                'rows':[{'text':r[0],'clip':'000.wav'} for r in script]}))
            self.assertEqual(load_capture(folder)[3],name)
            with patch('engine.shell_demo.prepare',side_effect=lambda profile,run:prepare(profile,run,root)):
                final=render(folder)
            self.assertTrue(final.is_file() and source.is_file())
            self.assertIn(name,(folder/'YouTube.txt').read_text())
            for index,lang in enumerate(('en','es','is','eu')):
                actual=read_srt(folder/f'wiresampler-demo-{lang}.srt')
                self.assertEqual([c[2] for c in actual],[r[index] for r in script])
                self.assertLess(actual[-1][1],11)
            self.assertTrue((root/'publication'/'wiresampler'/final.name).is_file())

if __name__=='__main__':unittest.main()
