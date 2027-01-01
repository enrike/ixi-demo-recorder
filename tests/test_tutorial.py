"""Timing and real-FFmpeg regressions; no GUI or downloaded music required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from apps.tutorial_text import ORDER, SCENES, TRANSLATIONS
from apps.tutorial_previous import PREVIOUS_EN, PREVIOUS_COMMON_EN
from apps.tutorial import TutorialLaukiGeometry, top_controls, TAKES
from engine.tutorial import encode_part, load_take, offset_cues, take_paths, revise_narration, latest_complete, copy_takes, BASE_TAKES, PREFIX, recover_common
from engine.tutorial_marks import ease_points
import subprocess
from engine.captions import media_duration, read_srt, write_captions
from engine.util import run


class TutorialTests(unittest.TestCase):
    def test_storyboard_complete(self):
        keys=sum((list(v) for v in ORDER.values()),[])
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(set(keys),set(SCENES))
        self.assertTrue(420<=sum(SCENES[key][1] for key in keys)+6<=500)
        for key in keys:
            self.assertEqual(len(TRANSLATIONS[SCENES[key][2]]),3)
            self.assertTrue(all(TRANSLATIONS[SCENES[key][2]]))

    def test_every_scene_dispatches_without_gui(self):
        for app,cls in TAKES.items():
            take=object.__new__(cls)
            take.slug=app
            seen=[]
            take.scene=lambda key,action: seen.append((key,action.__name__))
            take.perform()
            self.assertEqual(seen,[(key,key) for key in ORDER[app][1:]])

    def test_invalid_scene_rejected_before_capture(self):
        take=object.__new__(TAKES['lauki'])
        take.slug='lauki'
        take.cards=None
        with self.assertRaisesRegex(RuntimeError,'cards.*no callable'):
            take.prepare_narration()

    def test_lauki_0_5_geometry(self):
        geo=TutorialLaukiGeometry(100,10,1288,984)
        self.assertEqual(geo.cards()[0],dict(pad=6,control=309,sampling=404,sessions=440,settings=476))
        geo.open['control']=geo.open['settings']=False
        geo.open['sampling']=True
        coords=geo.controls()
        self.assertLess(coords['sampling'][1],coords['source'][1])
        self.assertLess(coords['record'][1],coords['sessions'][1])
        geo.open['sampling']=False
        geo.open['sessions']=True
        self.assertEqual(geo.controls()['import_session'][0]-geo.controls()['save'][0],51)
        self.assertLess(top_controls(geo,512,50)['play'][0],geo.controls()['rec_wav'][0])

    def test_take_rejects_missing_or_unsynchronized_cues(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            source,manifest=take_paths(folder,'lauki')
            source.parent.mkdir(parents=True)
            source.touch()
            cues=[[i*5,(i+1)*5,SCENES[k][2]] for i,k in enumerate(ORDER['lauki'])]
            data={'app':'lauki','source':'native-tutorial','duration':len(cues)*5,'scenes':cues}
            manifest.write_text(json.dumps(data))
            with patch('engine.tutorial.media_duration',return_value=data['duration']):
                self.assertEqual(load_take(folder,'lauki')[1],cues)
                data['scenes'][1][0]+=1
                manifest.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError,'mistimed'):
                    load_take(folder,'lauki')

    def test_eased_mouse_travel(self):
        points=list(ease_points((0,0),(500,100),20))
        self.assertEqual(points[-1],(500,100))
        self.assertLess(points[0][0],10)
        self.assertLess(500-points[-2][0],10)
        self.assertTrue(all(b[0]>=a[0] for a,b in zip(points,points[1:])))

    def test_overlay_tracks_window_coordinates_and_expires(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);source=folder/'test.mkv';part=folder/'part.mkv'
            run('ffmpeg','-hide_banner','-loglevel','error','-y',
                '-f','lavfi','-i','color=gray:s=320x240:r=30:d=3',
                '-f','lavfi','-i','sine=frequency=997:sample_rate=48000:duration=3',
                '-c:v','libx264','-pix_fmt','yuv420p','-ac','2','-c:a','pcm_s16le',source)
            marks={'size':[320,240],'pointer':[[.5,160,120]],'clicks':[[.5,160,120]],
                   'focus':[[.3,1.3,200,40,100,150]]}
            encode_part(source,part,media_duration(source),folder/'loudness.json',marks=marks)
            # Check visible gold pixels from the decoded output, not merely
            # presence of ASS commands. First check a ring and focus corner,
            # then ensure the highlights vanish.
            def gold_pixels(t,x,y,w,h):
                rgb=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',str(part),
                    '-vf',f'crop={w}:{h}:{x}:{y}', '-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
                return sum(r>150 and g>85 and r>g+15 and g>b+30
                           for r,g,b in zip(rgb[0::3],rgb[1::3],rgb[2::3]))
            self.assertGreater(gold_pixels(.7,870,450,180,180),100)
            self.assertGreater(gold_pixels(.7,1130,170,100,100),100)
            self.assertEqual(gold_pixels(2.5,870,450,180,180),0)
            self.assertEqual(gold_pixels(2.5,1130,170,100,100),0)

    def test_previous_cues_reused_without_recording(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);original=root/'20270101-090000';revised=root/'20270101-100000'
            for app,keys in ORDER.items():
                raw,m=take_paths(original,app)
                raw.parent.mkdir(parents=True)
                raw.write_bytes(b'original')
                cues=[[i*5,(i+1)*5,PREVIOUS_EN.get(k,SCENES[k][2])] for i,k in enumerate(keys)]
                m.write_text(json.dumps({'app':app,'source':'native-tutorial','duration':len(keys)*5,'scenes':cues}))
                (raw.parent/'tutorial-marks.json').write_text('{}')
            (original/(PREFIX+'-hybrid.mp4')).touch()
            (root/'20270101-093000').mkdir()
            def duration(path):
                return len(ORDER[path.parent.parent.name])*5
            with patch('engine.tutorial.media_duration',side_effect=duration),patch('engine.tutorial.render') as render:
                self.assertEqual(latest_complete(root),original)
                for app,keys in ORDER.items():
                    self.assertEqual(load_take(original,app)[1],[[i*5,(i+1)*5,SCENES[k][2]] for i,k in enumerate(keys)])
                revise_narration(original,revised)
                render.assert_called_once_with(revised)
                for app in ORDER:
                    raw,m=take_paths(original,app)
                    new_raw,new_m=take_paths(revised,app)
                    self.assertEqual(raw.read_bytes(),new_raw.read_bytes())
                    self.assertEqual(m.read_bytes(),new_m.read_bytes())
                    self.assertEqual((new_raw.parent/'tutorial-marks.json').read_text(),'{}')
                with self.assertRaises(ValueError):
                    revise_narration(original,original)
                raw,m=take_paths(original,'lauki')
                data=json.loads(m.read_text())
                data['scenes'][0][2]='unrelated capture'
                m.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    load_take(original,'lauki')

    def test_extend_legacy_run_copies_only_available_takes(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);original=root/'old';extended=root/'extension'
            for app in BASE_TAKES:
                raw,m=take_paths(original,app)
                raw.parent.mkdir(parents=True)
                raw.write_bytes(b'old footage')
                cues=[[i*5,(i+1)*5,PREVIOUS_EN[k]] for i,k in enumerate(ORDER[app])]
                m.write_text(json.dumps({'app':app,'source':'native-tutorial','duration':len(cues)*5,'scenes':cues}))
            (original/(PREFIX+'-hybrid.mp4')).touch()
            with patch('engine.tutorial.media_duration',side_effect=lambda p:len(ORDER[p.parent.parent.name])*5):
                self.assertEqual(latest_complete(root),original)
                copy_takes(original,extended,BASE_TAKES)
                for app in BASE_TAKES:
                    self.assertTrue(take_paths(extended,app)[0].is_file())
                self.assertFalse(take_paths(extended,'lauki-common')[0].exists())
                with self.assertRaises(ValueError):
                    latest_complete(root,tuple(ORDER))

    def test_old_copy_scene_requires_new_common_take(self):
        # Do not narrate a new menu demonstration over old footage that did
        # not show either of the menus.
        app='lauki-common'
        cues=[[i*15,(i+1)*15,SCENES[k][2]] for i,k in enumerate(ORDER[app])]
        index=ORDER[app].index('copy_items')
        cues[index][2]='Another common gesture is dragging with the right mouse button to copy a sound to another item. Add Shift, where supported, to copy its other settings too, without moving the destination.'
        from engine.tutorial import validate_cues
        with self.assertRaises(ValueError):
            validate_cues(app,cues,len(cues)*15)

    def test_old_spanish_narration_cue_is_corrected_without_recording(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);app='lauki-common'
            raw,m=take_paths(folder,app)
            raw.parent.mkdir(parents=True)
            raw.touch()
            keys=ORDER[app]
            cues=[[i*15,(i+1)*15,PREVIOUS_COMMON_EN.get(k,SCENES[k][2])] for i,k in enumerate(keys)]
            m.write_text(json.dumps({'app':app,'source':'native-tutorial','duration':len(keys)*15,'scenes':cues}))
            with patch('engine.tutorial.media_duration',return_value=len(keys)*15):
                _,revised,_=load_take(folder,app)
            idx=keys.index('mute_lock')
            self.assertEqual(revised[idx][:2],cues[idx][:2])
            self.assertTrue(revised[idx][2].startswith('Where ixi items have Mute and Lock'))
            self.assertNotEqual(cues[idx][2],revised[idx][2])
            write_captions(revised,folder,'test',TRANSLATIONS)
            self.assertEqual(read_srt(folder/'test-en.srt')[idx][2],revised[idx][2])
            self.assertEqual(read_srt(folder/'test-es.srt')[idx][2],PREVIOUS_COMMON_EN['mute_lock'])
            for lang in ('en','es','is','eu'):
                self.assertEqual(read_srt(folder/f'test-{lang}.srt')[idx][:2],revised[idx][:2])

    def test_completed_common_recovery_with_silent_settings(self):
        for audible_seconds,accepted in ((7,True),(1,False)):
            with self.subTest(audible_seconds=audible_seconds),tempfile.TemporaryDirectory() as d:
                folder=Path(d)
                source,manifest=take_paths(folder,'lauki-common')
                diag=source.parent;diag.mkdir(parents=True)
                partial=diag/'partial-capture.mkv'
                count=len(ORDER['lauki-common'])
                run('ffmpeg','-hide_banner','-loglevel','error','-y',
                    '-f','lavfi','-i',f'color=gray:s=64x64:r=30:d={count}',
                    '-f','lavfi','-i',f'sine=frequency=997:sample_rate=48000:duration={audible_seconds}',
                    '-af','apad','-t',str(count),'-c:v','libx264','-c:a','pcm_s16le','-ac','2',partial)
                duration=media_duration(partial)
                cues=[[i,i+1,SCENES[k][2]] for i,k in enumerate(ORDER['lauki-common'])]
                cues[-1][1]=duration
                (diag/'partial-cues.json').write_text(json.dumps(cues))
                (diag/'error.txt').write_text('RuntimeError: Native audio silence: inspect raw-outro-volume.txt before normalizing.')
                if accepted:
                    self.assertTrue(recover_common(folder))
                    self.assertEqual(load_take(folder,'lauki-common')[1],cues)
                    self.assertTrue(partial.is_file())
                else:
                    with self.assertRaisesRegex(RuntimeError,'Missing app sound'):
                        recover_common(folder)
                    self.assertFalse(source.exists())
                    self.assertFalse(manifest.exists())

    def test_frame_aligned_real_ffmpeg_segment_and_subtitles(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);source=folder/'test.mkv';part=folder/'part.mkv'
            # Diagnostic non-musical sine signal tests sound retention.
            run('ffmpeg','-hide_banner','-loglevel','error','-y',
                '-f','lavfi','-i','color=gray:s=320x240:r=30:d=3',
                '-f','lavfi','-i','sine=frequency=997:sample_rate=48000:duration=3',
                '-c:v','libx264','-pix_fmt','yuv420p','-ac','2','-c:a','pcm_s16le',source)
            duration=encode_part(source,part,media_duration(source),folder/'loudness.json',intro_title=True)
            self.assertAlmostEqual(duration,88/30)
            self.assertAlmostEqual(media_duration(part),duration,delta=.05)
            en=SCENES['intro'][2]
            cues=offset_cues([[0,3,en]],10,duration)
            self.assertAlmostEqual(cues[0][1],10+duration)
            write_captions(cues,folder,'test',TRANSLATIONS)
            times=[read_srt(folder/f'test-{lang}.srt')[0][:2] for lang in ('en','es','is','eu')]
            self.assertTrue(all(t==times[0] for t in times))


if __name__=='__main__':
    unittest.main()
