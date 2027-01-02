import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch, Mock
from apps.tutorial_clinamen import ClinamenTutorial, CHAPTERS, ROWS, TRANSLATIONS, card_geometry, slider_point, cluster
from apps.clinamen_native import Geometry
from engine.instrument_storyboard import load_storyboard, all_rows
from engine.instrument_tutorial import load_capture, load_voice, OUTRO, INSTRUMENTS, tutorial_class
from engine.captions import read_srt, write_captions
from engine.tutorial import encode_part
from engine.history_montage import end_card_png
from engine.util import run

class InstrumentTutorialTest(unittest.TestCase):
    def test_sentences_and_actions(self):
        actions=object.__new__(ClinamenTutorial).scene_actions()
        self.assertEqual([a[0] for a in actions],[r[0] for r in ROWS])
        self.assertEqual(len(actions),32)
        self.assertEqual(len(TRANSLATIONS),len(ROWS))
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            cues=[[i*5,i*5+4,row[0]] for i,row in enumerate(ROWS)]
            write_captions(cues,folder,'test',TRANSLATIONS)
            for index,lang in enumerate(('en','es','is','eu')):
                self.assertEqual([c[2] for c in read_srt(folder/f'test-{lang}.srt')],[r[index] for r in ROWS])
    def test_all_profiles_actions_and_languages(self):
        for app in INSTRUMENTS:
            with self.subTest(app=app), tempfile.TemporaryDirectory() as d:
                rows=all_rows(load_storyboard(app))
                actions=object.__new__(tutorial_class(app)).scene_actions()
                self.assertEqual([a[0] for a in actions],[r[0] for r in rows])
                cues=[[i*5,i*5+4,row[0]] for i,row in enumerate(rows)]
                folder=Path(d)
                write_captions(cues,folder,'test',{en:tuple(rest) for en,*rest in rows})
                for index,lang in enumerate(('en','es','is','eu')):
                    self.assertEqual([c[2] for c in read_srt(folder/f'test-{lang}.srt')],[r[index] for r in rows])
                self.assertEqual(len({r[0] for r in rows}),len(rows))

    def test_background_clicks_vary_and_avoid_objects(self):
        take=object.__new__(tutorial_class('grainbox'))
        take.pointer=lambda:(100,100)
        points=[(100,100),(180,100),(100,180),(180,180),(260,100)]
        chosen=[take.empty_field_point(points,[(100,100)],36) for _ in range(4)]
        self.assertEqual(len(set(chosen)),4)
        self.assertNotIn((100,100),chosen)

    def test_deselect_does_not_click_fixed_corner(self):
        for app in ('clinamen','spindrum','lauki'):
            with self.subTest(app=app):
                take=object.__new__(tutorial_class(app))
                take.key=Mock();take.click=Mock();take.x=Mock()
                if app=='lauki':
                    take.click_pad=Mock()
                    take.select_pad('A')
                    take.click_pad.assert_called_once_with('A')
                else:take.deselect()
                take.key.assert_called_once_with('Escape')
                take.click.assert_not_called()

    def test_lauki_resample_and_final_loop_order(self):
        take=object.__new__(tutorial_class('lauki'))
        with tempfile.TemporaryDirectory() as d:
            take.home=take.diagnostic=Path(d)
            sample=Path(d)/'rec-test.wav'
            sample.touch()
            calls=[]
            for name in ('ctrl','hold','settle','verify_sample_audio','card','click_pad',
                         'snapshot','hold_pad','move_pad'):
                setattr(take,name,lambda *args, name=name:calls.append((name,*args)))
            take.sample_capture()
            clicked=[c for c in calls if c[0]=='click_pad']
            self.assertEqual(clicked,[('click_pad','F')])
            self.assertLess(calls.index(('ctrl','play')),calls.index(('click_pad','F')))
            calls.clear()
            take.perform_gestures()
            take.perform_end()
            self.assertEqual([c for c in calls if c[0]=='click_pad'],[('click_pad','H')])
            self.assertIn(('move_pad','H',(-.22,.14)),calls)

    def test_shell_fixture_and_folded_geometry(self):
        from apps.tutorial_shell import Geometry as ShellGeometry, ShellTutorial
        with tempfile.TemporaryDirectory() as d:
            take=object.__new__(ShellTutorial)
            take.work=Path(d)
            take.session_path=take.work/'original.json'
            original={'app':'Shell','settings':{'bpm':140,'pitchGrid':'scale','masterVolumeDb':.2},
               'shapes':[{'x':.1+i*.1,'y':.35,'points':[{'x':10,'y':20,'volume':1},None,None,None],
                          'volume':.7,'rotation':30,'buffer':{'path':'/missing.wav'},'lock':True}
                         for i in range(8)],
               'sequence':[{'beats':b,'on':True} for b in (1,4,2,7,1,5,3,5)],'sequenceUnit':'bar'}
            take.session_path.write_text(json.dumps(original))
            take.prepare_files()
            data=json.loads(take.layout.read_text())
            self.assertEqual(len(data['shapes']),8)
            self.assertEqual(data['app'],'WireSampler')
            self.assertEqual(data['sequence'],original['sequence'])
            self.assertEqual(data['sequenceUnit'],'bar')
            self.assertEqual(data['settings']['pitchGrid'],'scale')
            self.assertTrue(all(not s['lock'] and s['buffer'] is None for s in data['shapes']))
            self.assertEqual(data['shapes'][0]['points'],original['shapes'][0]['points'])
            self.assertEqual(json.loads(take.session_path.read_text()),original)
            self.assertAlmostEqual(take.input_seconds,12)
            self.assertFalse(any('scenes' in name.lower() or 'scenes' in text.lower()
                                 for text,name,_ in take.scene_actions()))
        g=ShellGeometry(250,30,1288,984)
        g.open.update(shape=False,sessions=True)
        self.assertNotIn("scenes",g.open)
        self.assertNotIn("scenes",g.controls())
        self.assertEqual(g.controls()['import_session'][1],g.ay+234)
        g.open.update(shape=True,sessions=False)
        for key in ('protect','speed','waveform','sampling','shape7','loop_way','loop_start','chance','random_fill'):
            x,y=g.controls()[key]
            self.assertTrue(g.ax+g.aw<x<g.ex+g.ew and g.ay<y<g.ay+g.ah)
        self.assertLess(g.controls()['protect'][1],g.controls()['loop_way'][1])
        self.assertLess(g.controls()['loop_way'][1],g.controls()['random_fill'][1])
        self.assertLess(g.controls()['random_fill'][1],g.controls()['chance'][1])
        self.assertLess(g.controls()['chance'][1],g.controls()['clear_move'][1])
        self.assertLess(g.controls()['clear_move'][1],g.controls()['speed'][1])
        self.assertLess(g.controls()['speed'][1],g.controls()['waveform'][1])
        for p in (g.slot(0,4),g.quad((0,.5)),g.quad((.65,.23)),g.point((.82,.31))):
            self.assertTrue(g.ax<p[0]<g.ax+g.aw and g.ay<p[1]<g.ay+g.ah)

    def test_shell_edits_recorded_start_handle(self):
        from apps.tutorial_shell import Geometry, ShellTutorial
        take=object.__new__(ShellTutorial)
        take.geo=Geometry(250,30,1288,984)
        take.pos=[(.13,.47),(.3,.4),(.4485,.5667)]
        for name in ('select','move','x','walk_pointer','ctrl','hold',
                     'highlight','drag','settle','snapshot'):
            setattr(take,name,Mock())
        take.record_path()
        start=take.geo.point(take.pos[2])
        self.assertEqual(take.walk_pointer.call_args_list[0].args[0],start)
        self.assertEqual(take.walk_pointer.call_args_list[-1].args[1],start)
        take.enable_path_edit()
        take.edit_path()
        take.highlight.assert_called_once_with(start)
        take.drag.assert_called_once_with(start,take.geo.point((.53,.73)),1.6)
        self.assertEqual([c.args for c in take.ctrl.call_args_list],
                         [('edit_paths',),('edit_paths',)])
        self.assertEqual([c.args for c in take.snapshot.call_args_list],
                         [('recorded-path-handles',),('edited-recorded-path',)])

    def test_shell_preparation_uses_no_removed_card(self):
        take=object.__new__(tutorial_class('wiresampler'))
        take.layout=Path('/tmp/shell.json')
        take.card=Mock();take.ctrl=Mock();take.snapshot=Mock();take.choose=Mock();take.connect_input=Mock()
        with patch('apps.tutorial_shell.sleep'):
            take.prepare_app()
        self.assertEqual([x.args for x in take.card.call_args_list],
                         [('shape',False),('sessions',True),('sessions',False),('shape',True)])
        take.choose.assert_called_once_with(take.layout)

    def test_jack_file_input_window_and_wrap(self):
        from engine.jack_file_input import block_parts, best_start, RATE
        self.assertEqual(list(block_parts(8,5,3,10)),[(8,0,2),(3,2,3)])
        data=[0.0]*RATE+[.5]*RATE+[.4]*RATE
        self.assertEqual(best_start(data,data,seconds=1),RATE)

    def test_voice_manifest_keeps_the_english_slot(self):
        with tempfile.TemporaryDirectory() as d:
            diag=Path(d);voice=diag/'prepared-voice';voice.mkdir()
            (voice/'000.wav').write_bytes(b'test data')
            rows=[ROWS[0]]
            data={'language':'en','credit':'test','rows':[{'text':rows[0][0],'clip':'000.wav'}]}
            path=diag/'prepared-voice.json';path.write_text(json.dumps(data))
            synth,_=load_voice(diag,rows)
            synth(rows[0][0],diag/'copy.wav')
            self.assertEqual((diag/'copy.wav').read_bytes(),b'test data')
            data['rows'][0]['text']=rows[0][1]
            path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):load_voice(diag,rows)

    def test_geometry(self):
        for size in [(1288,984),(1260,750)]:
            g=Geometry(100,10,*size)
            for card,offset in [('motion',59),('plate',101),('source',208)]:
                x,y=slider_point(g,card,offset,.5,card=='source')
                self.assertTrue(g.panel_x<x<g.ex+g.ew and g.ay<y<g.ay+g.ah)
            for i in range(5):
                x,y=g.point(cluster(g,i))
                self.assertTrue(g.ax<x<g.panel_x and g.ay<y<g.ay+g.ah)
    def test_capture_validation(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);diag=folder/'diagnostics';diag.mkdir()
            cues=[[i*5,(i+1)*5,r[0]] for i,r in enumerate(ROWS)]
            duration=len(cues)*5+OUTRO+1
            data={'app':'clinamen-tutorial','source':'native-instrument-tutorial','duration':duration,'scenes':cues}
            manifest=diag/'tutorial-cues.json';manifest.write_text(json.dumps(data))
            (diag/'tutorial-marks.json').write_text('{}')
            with patch('engine.instrument_tutorial.media_duration',return_value=duration):
                self.assertEqual(load_capture(folder)[1],cues)
                with self.assertRaises(ValueError):load_capture(folder,'lauki')
                data['scenes'][-1][2]=ROWS[-1][1]
                manifest.write_text(json.dumps(data))
                with self.assertRaises(ValueError):load_capture(folder)
    def test_end_card_preserves_stereo_and_frames(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);src=folder/'test.mkv';dest=folder/'result.mkv'
            run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','lavfi','-i','color=gray:s=320x240:r=30:d=3',
                '-f','lavfi','-i','sine=frequency=997:sample_rate=48000:duration=2.4',
                '-c:v','libx264','-pix_fmt','yuv420p','-ac','2','-c:a','pcm_s16le',src)
            seconds=encode_part(src,dest,3,folder/'report.json',intro_title='Clinamen - instrument tutorial',
                                outro_card=end_card_png(folder),outro_seconds=1)
            self.assertGreater(seconds,2.9)
            # encode_part checks exact video frame count and stereo audio.
            self.assertTrue(dest.is_file())
            from engine.captions import media_duration
            self.assertAlmostEqual(media_duration(dest),seconds,delta=.05)
            # Sample an unobstructed corner before and during the logo.
            def corner(t):
                return subprocess.check_output(['ffmpeg','-nostdin','-v','error',
                    '-ss',str(t),'-i',str(dest),'-frames:v','1','-vf','crop=16:16:10:10',
                    '-pix_fmt','rgb24','-f','rawvideo','-'])
            self.assertLess(max(corner(.5)),100)
            self.assertGreater(min(corner(2.5)),235)

if __name__=='__main__':unittest.main()
