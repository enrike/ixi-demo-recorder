"""Offline checks for motion footage and chronology; no external media fetched."""
from pathlib import Path
import ast
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from engine import history_assets as ha
from engine.history_soundtrack import attach_history_soundtrack


class HistoricalAssetTests(unittest.TestCase):
    def test_provided_threnoscope_still_uncropped_and_silent(self):
        from engine import history_montage as hm
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);cache=root/hm.CLASSIC_CACHE
            dest=ha.prepare_threnoscope(cache)
            self.assertEqual(ha.prepare_threnoscope(cache),dest)
            video,seconds,audio,intervals=hm.latest_demo(root,'site-threnoscope')
            self.assertEqual(video,dest)
            self.assertAlmostEqual(seconds,14.,places=2)
            self.assertEqual(intervals,[])
            streams=ha.probe(dest)['streams']
            self.assertEqual([(v['codec_type'],v['width'],v['height']) for v in streams],[('video',1920,1080)])
            rgb=ha.sp.check_output(['ffmpeg','-v','error','-ss','5','-i',str(dest),'-frames:v','1',
                                    '-vf','scale=192:108,format=rgb24','-f','rawvideo','-threads','1','-'])
            self.assertTrue(all(x>245 for x in rgb[:30]))  # white, not stretched or cropped
            self.assertTrue(any(max(rgb[i:i+3])-min(rgb[i:i+3])>30 for i in range(0,len(rgb),3)))

    def test_motion_scan_rejects_a_still(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);still=p/'still.mp4';moving=p/'moving.mp4'
            for path,pattern in ((still,'color=blue:s=320x240:r=8'),(moving,'testsrc2=s=320x240:r=8')):
                ha.ff('-f','lavfi','-i',pattern,'-t','14','-an','-c:v','libx264','-threads','2',path)
            with self.assertRaisesRegex(ValueError,'No sustained'):
                ha.active_window(still)
            start,seconds=ha.active_window(moving)
            self.assertGreater(seconds,10)
            self.assertGreaterEqual(start,0)

    def test_archive_picture_never_overmagnified(self):
        for size,expected in [((320,240),(640,480)),((640,480),(1280,960)),
                              ((1280,720),(1920,1080)),((1920,1080),(1920,1080)),
                              ((3840,2160),(1920,1080))]:
            region=ha.archive_picture_region({'width':size[0],'height':size[1]})
            self.assertEqual((region['width'],region['height']),expected)
            self.assertEqual((region['x']%2,region['y']%2),(0,0))
        region=ha.archive_picture_region({'width':720,'height':480,'sample_aspect_ratio':'8:9'})
        self.assertEqual((region['width'],region['height']),(1280,960))

    def test_actual_low_resolution_archive_stays_inset_and_moving(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);source=p/'source.mp4';dest=p/'inset.mp4'
            ha.ff('-f','lavfi','-i','testsrc2=s=320x240:r=8','-t','14','-an',
                  '-c:v','libx264','-threads','2',source)
            with patch.dict(os.environ,{'IXI_HISTORY_IXIQUARKS_VIDEO':str(source)}):
                ha.record_ixiquarks(dest)
            meta=ha.probe(dest)
            self.assertEqual([(v['codec_type'],v['width'],v['height']) for v in meta['streams']],
                             [('video',1920,1080)])
            report=json.loads(dest.with_suffix('.json').read_text())
            self.assertEqual(report['source_resolution'],[320,240])
            self.assertEqual(report['picture_region'],dict(width=640,height=480,x=640,y=300))
            # Inspect decoded pixels, not just the intended filter geometry.
            frame=ha.sp.check_output(['ffmpeg','-v','error','-i',str(dest),'-frames:v','1',
                                      '-vf','format=gray','-f','rawvideo','-threads','1','-'])
            self.assertEqual(len(frame),1920*1080)
            for x,y in [(10,10),(630,350),(1290,350),(700,290),(700,790)]:
                self.assertLess(abs(frame[1920*y+x]-32),5)
            row=frame[1920*350+650:1920*350+1270]
            self.assertGreater(max(row)-min(row),60)

    def test_local_recording_with_real_audio_preferred_and_refreshed(self):
        from engine import history_montage as hm
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);cache=root/hm.CLASSIC_CACHE;folder=root/ha.LIVE_IXIQUARKS_FOLDER;folder.mkdir()
            source=folder/'new-performance.mkv'
            ha.ff('-f','lavfi','-i','testsrc2=s=320x240:r=8','-f','lavfi','-i','sine=frequency=380:sample_rate=48000',
                  '-t','16','-ac','2','-c:a','pcm_s16le','-c:v','libx264','-threads','2',source)
            with patch.dict(os.environ,{'IXI_HISTORY_IXIQUARKS_VIDEO':str(source)}):
                dest=ha.prepare_local_ixiquarks(cache)
                self.assertEqual(dest,cache/ha.LIVE_IXIQUARKS_CACHE)
                self.assertIsNotNone(next((s for s in ha.probe(dest)['streams'] if s['codec_type']=='audio'),None))
                report=json.loads(dest.with_suffix('.json').read_text())
                self.assertEqual(report['audio'],'local-clean-stereo')
                self.assertEqual(hm.latest_demo(root,'classic-ixiquarks')[0],dest)
                self.assertTrue(hm.latest_demo(root,'classic-ixiquarks')[3])
                with patch.object(ha,'record_live_ixiquarks') as recorder:
                    self.assertEqual(ha.prepare_local_ixiquarks(cache),dest)
                    recorder.assert_not_called()

    def test_download_demands_video_only_format(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            def download(args,check):
                self.assertIn('--ignore-config',args)
                fmt=args[args.index('--format')+1]
                self.assertTrue(all('acodec=none' in variant for variant in fmt.split('/')))
                (folder/'source.webm').touch()
            with patch.object(ha.shutil,'which',return_value='/usr/bin/yt-dlp'),patch.object(ha.sp,'run',side_effect=download),patch.object(ha,'probe',return_value={'streams':[{'codec_type':'video'}]}):
                self.assertEqual(ha.video_only_download(ha.IXIQUARKS_URLS[0],folder),folder/'source.webm')
            with patch.object(ha.shutil,'which',return_value='/usr/bin/yt-dlp'),patch.object(ha.sp,'run',side_effect=download),patch.object(ha,'probe',return_value={'streams':[{'codec_type':'video'},{'codec_type':'audio'}]}):
                with self.assertRaisesRegex(ValueError,'video-only'):
                    ha.video_only_download(ha.IXIQUARKS_URLS[0],folder)

    def test_no_narrated_soundtrack_without_clean_stem(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);sound=p/'FishTank-demo-hybrid.mp4';sound.touch()
            with self.assertRaisesRegex(ValueError,'clean diagnostics'):
                attach_history_soundtrack(p/'raw.mkv',sound,p/'new.mkv',p)

    def test_history_has_no_automatic_music_and_rejects_legacy_master(self):
        from engine.history_policy import write_history_policy,require_music_free_master
        from record_demo import history_soundtrack
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);music=folder/'old.wav';music.touch()
            with patch.dict(os.environ,{'IXI_HISTORY_SOUNDTRACK':str(music)}):
                self.assertIsNone(history_soundtrack(None))
                self.assertEqual(history_soundtrack(music),music)
            with self.assertRaisesRegex(ValueError,'new music-free master'):
                require_music_free_master(folder)
            write_history_policy(folder,music)
            with self.assertRaisesRegex(ValueError,'new music-free master'):
                require_music_free_master(folder)
            write_history_policy(folder)
            require_music_free_master(folder)

    def test_history_never_navigates_to_the_live_desktop_txalaparta(self):
        source=Path(__file__).resolve().parents[1]/'apps/ixi_history.py'
        tree=ast.parse(source.read_text())
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='perform')
        urls=[n.args[0].value for n in ast.walk(method) if isinstance(n,ast.Call)
              and isinstance(n.func,ast.Attribute) and n.func.attr=='navigate'
              and n.args and isinstance(n.args[0],ast.Constant)]
        self.assertNotIn('https://enrike.ixi-audio.net/Txalaparta/',urls)
        self.assertIn('txalaparta/digital/index_es.html',urls) # historical research, not live desktop app

    def test_platforms_spoken_only_at_end(self):
        source=Path(__file__).resolve().parents[1]/'apps/ixi_history.py'
        tree=ast.parse(source.read_text())
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='perform')
        calls=[n.args[1].id for n in ast.walk(method) if isinstance(n,ast.Call)
               and isinstance(n.func,ast.Attribute) and n.func.attr=='begin']
        self.assertEqual(len(calls),21)
        self.assertEqual(calls[:3],['C02','C02B','C03'])
        self.assertEqual(calls[-3:],['C20','C15','C21'])
        self.assertEqual(len(set(calls)),len(calls))
