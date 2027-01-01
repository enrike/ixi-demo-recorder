"""Timing and real-FFmpeg regressions; no GUI or downloaded music required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from apps.tutorial_text import ORDER, SCENES, TRANSLATIONS
from apps.tutorial import TutorialLaukiGeometry, top_controls, TAKES
from engine.tutorial import encode_part, load_take, offset_cues, take_paths
from engine.captions import media_duration, read_srt, write_captions
from engine.util import run


class TutorialTests(unittest.TestCase):
    def test_storyboard_complete(self):
        keys=sum((list(v) for v in ORDER.values()),[])
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(set(keys),set(SCENES))
        self.assertTrue(390<=sum(SCENES[key][1] for key in keys)+6<=440)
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

    def test_frame_aligned_real_ffmpeg_segment_and_subtitles(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);source=folder/'test.mkv';part=folder/'part.mkv'
            # Diagnostic non-musical sine signal tests sound retention.
            run('ffmpeg','-hide_banner','-loglevel','error','-y',
                '-f','lavfi','-i','color=gray:s=320x240:r=30:d=3',
                '-f','lavfi','-i','sine=frequency=997:sample_rate=48000:duration=3',
                '-c:v','libx264','-pix_fmt','yuv420p','-ac','2','-c:a','pcm_s16le',source)
            duration=encode_part(source,part,media_duration(source),folder/'loudness.json')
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
