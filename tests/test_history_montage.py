import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from engine import history_montage as hm

class HistoryMontageTests(unittest.TestCase):
    def history_run(self,base,name,edited=False):
        folder=base/name;diag=folder/'diagnostics';diag.mkdir(parents=True)
        (diag/'landscape-layout.json').write_text(json.dumps({'layout':hm.NARRATED_LAYOUT}))
        video=folder/hm.HISTORY_VIDEO;video.write_bytes(b'edited' if edited else b'original')
        if edited:(diag/'history-montage.json').write_text(json.dumps({'source':str(diag/'unvalidated-hybrid.mp4')}))
        return folder

    def test_saved_master_survives_candidate_replacement(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);folder=self.history_run(base,'run',True)
            diag=folder/'diagnostics';candidate=diag/'unvalidated-hybrid.mp4'
            candidate.write_bytes(b'original')
            master=hm.save_website_base(candidate,diag)
            edited=diag/'edited.mp4';edited.write_bytes(b'edited')
            edited.replace(candidate)
            self.assertEqual(master.read_bytes(),b'original')
            self.assertEqual(candidate.read_bytes(),b'edited')
            self.assertEqual(hm.find_website_source(base),(master,folder))
            self.assertEqual(hm.find_website_source(base,str(folder/hm.HISTORY_VIDEO)),(master,folder))
            moved=base/'moved';folder.rename(moved)
            self.assertEqual(hm.find_website_source(base),(moved/'diagnostics'/hm.WEBSITE_BASE,moved))

    def test_previous_montage_resolves_original_from_report(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);original=self.history_run(base,'original')
            edited=self.history_run(base,'edited',True)
            (edited/'diagnostics/history-montage.json').write_text(json.dumps({
                'source':str(original/hm.HISTORY_VIDEO)}))
            self.assertEqual(hm.find_website_source(base,str(edited)),(original/hm.HISTORY_VIDEO,original))
            # The recorded absolute parent may have moved with the repository.
            (edited/'diagnostics/history-montage.json').write_text(json.dumps({
                'source':str(base/'previous-path'/'original'/hm.HISTORY_VIDEO)}))
            self.assertEqual(hm.find_website_source(base,str(edited)),(original/hm.HISTORY_VIDEO,original))

    def test_only_edited_history_reports_actionable_error(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t);folder=self.history_run(base,'edited',True)
            with self.assertRaisesRegex(ValueError,'Run ./record-demo.sh ixi-history once'):
                hm.find_website_source(base)
            (folder/'diagnostics/partial-capture.mkv').touch()
            with self.assertRaisesRegex(ValueError,'--recover'):
                hm.find_website_source(base)

    def test_plan(self):
        cues=[[i*15,i*15+5,str(i)] for i in range(21)]
        available={slug:(Path(slug+'.mp4'),85) for shots in [hm.INTRO_SITE,hm.OPENING,*hm.PLAN.values(),*hm.GAP_PLAN.values()] for slug,_,_ in shots}
        cuts=hm.plan_cuts(cues,315,available)
        self.assertGreaterEqual(len(cuts),20)
        opening=[c for c in cuts if c['scene']==1 and c['app']!='site-ixi-home']
        intro=cuts[0]
        self.assertEqual(intro['app'],'site-ixi-home')
        self.assertEqual(intro['start_frame'],0)
        self.assertGreaterEqual(intro['end_frame'],3*30)
        self.assertEqual(intro['end_frame'],opening[0]['start_frame'])
        self.assertEqual(len(opening),len(hm.OPENING))
        self.assertGreaterEqual(opening[0]['start_frame'],round(cues[0][1]*30))
        self.assertLessEqual(opening[-1]['end_frame'],900)
        self.assertTrue(all(c['end_frame']-c['start_frame']>=5*30 for c in cuts if not c['app'].startswith('site-')))
        self.assertEqual(len({c['source'] for c in cuts}),len(cuts))
        self.assertTrue(all(c['app'].startswith('classic-') or c['app'] in ('ixilang','fishtank') for c in cuts if c['scene']<14 and not c['app'].startswith('site-')))
        self.assertEqual([c['scene'] for c in cuts if c['app']=='fishtank'],[9])
        principal={'classic-'+s for s in ('spindrum','lauki','grainbox','slicer','picker','connector','ixiquarks')}
        self.assertTrue(principal <= {c['app'] for c in cuts})
        self.assertTrue(any(c['app']=='site-thor' and c['scene']==13 for c in cuts))
        self.assertEqual([x['app'] for x in cuts if x['scene']==12],['site-threnoscope','site-sonic-writing'])
        self.assertLess(next(x['start_frame'] for x in cuts if x['app']=='site-threnoscope'),round(cues[11][0]*30))
        self.assertTrue(any(c['app']=='site-sonic-writing' and c['scene']==12 for c in cuts))
        self.assertEqual([x['app'] for x in cuts if x['scene']==8],['ixilang'])
        self.assertFalse(any(x['scene']>=19 for x in cuts))
        self.assertTrue(all(a['end_frame']<=b['start_frame'] for a,b in zip(cuts,cuts[1:])))
        self.assertTrue(all(c['end_frame']<309*30 for c in cuts))
        self.assertGreater(sum(max(0,min(c['end_frame'],120*30)-max(c['start_frame'],40*30)) for c in cuts),40*30)
        self.assertEqual(hm.plan_cuts(cues,315,{}),[])
        removed=hm.website_pauses(cues,cuts,315*30)
        self.assertGreater(sum(b-a for a,b in removed),10*30)
        self.assertFalse(any(c['start_frame']<b and c['end_frame']>a for c in cuts for a,b in removed))
        retimed=hm.retime_cues(cues,removed)
        self.assertEqual([x[2] for x in retimed],[x[2] for x in cues])
        for old,new in zip(cues,retimed):self.assertAlmostEqual(old[1]-old[0],new[1]-new[0],places=5)
        self.assertLess(retimed[-1][0],cues[-1][0])
        stable=hm.stabilize_website_gaps(cuts,available)
        self.assertTrue(all(b-a>=hm.MIN_WEBSITE_FRAMES for a,b in hm.web_gaps(stable,315*30)))
        removed=hm.website_pauses(cues,stable,315*30)
        keep=hm.keep_ranges(315*30,removed)
        self.assertTrue(all(min(b,hi)-max(a,lo)>=hm.MIN_WEBSITE_FRAMES
                            for lo,hi in hm.web_gaps(stable,315*30) for a,b in keep if max(a,lo)<min(b,hi)))
        hm.retime_cues(cues,removed)


    def test_fishtank_prioritized_in_backyard_with_clean_listening_excerpt(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'FishTank-demo-hybrid.mp4'
            path.with_name('FishTank-demo-en.srt').write_text(
                '1\n00:00:30,000 --> 00:00:34,000\nTrails leave traces on screen.\n\n'
                '2\n00:00:45,000 --> 00:00:49,000\nObjects also excite resonances when they pass close to one another.\n\n'
                '3\n00:00:58,000 --> 00:01:01,000\nShare generates a link.\n')
            cues=[[i*15,i*15+5,str(i)] for i in range(21)]
            # Short chapter: only the requested FishTank insert fits.
            cues[9][0]=cues[8][0]+8
            available={'fishtank':(path,100.,None,[]),
                       'classic-worms':(Path('worms.mp4'),85.),
                       'classic-micworld':(Path('micworld.mp4'),85.)}
            cuts=hm.plan_cuts(cues,315,available)
            self.assertEqual([(c['app'],c['scene']) for c in cuts],[('fishtank',9)])
            self.assertGreaterEqual(cuts[0]['source_start'],45.)
            self.assertLessEqual(cuts[0]['source_start']+(cuts[0]['end_frame']-cuts[0]['start_frame'])/hm.FPS,57.65)
            # If no actual FishTank demo is available, retain the classic fallback.
            del available['fishtank']
            self.assertEqual([c['app'] for c in hm.plan_cuts(cues,315,available)],['classic-worms'])

    def test_short_web_flashes_are_bridged_with_synced_source(self):
        def clip(app,start,end,offset):
            return dict(app=app,scene=4,start_frame=start,end_frame=end,source_start=offset,
                        source=app+'.mp4',audio_source=app+'.wav',audio_intervals=[(0.,60.)],view='full')
        # Multiple 0.3–1.2s gaps like the viewer reported, no speech removed.
        cuts=[clip('lauki',300,480,12.),clip('slicer',489,669,15.),
              clip('spindrum',705,885,20.),clip('stocksynth',900,1080,25.)]
        available={c['app']:(Path(c['source']),60.) for c in cuts}
        new=hm.stabilize_website_gaps(cuts,available)
        self.assertEqual(len(new),4)
        self.assertTrue(all(a['end_frame']==b['start_frame'] for a,b in zip(new,new[1:])))
        self.assertEqual(new[0]['source_start'],12.)
        self.assertEqual(new[0]['audio_source'],'lauki.wav')
        self.assertEqual(cuts[0]['end_frame'],480) # original untouched

    def test_pause_edits_cannot_create_subsecond_website_fragments(self):
        cuts=[dict(start_frame=300,end_frame=600),dict(start_frame=900,end_frame=1200)]
        # Old pause trim left only eight frames of website on each side.
        removed=hm.protect_website_holds([(608,892)],cuts,1500)
        self.assertEqual(removed,[(600+hm.MIN_WEBSITE_FRAMES,900-hm.MIN_WEBSITE_FRAMES)])
        keep=hm.keep_ranges(1500,removed)
        fragments=[min(b,hi)-max(a,lo) for lo,hi in hm.web_gaps(cuts,1500)
                   for a,b in keep if max(a,lo)<min(b,hi)]
        self.assertTrue(all(n>=hm.MIN_WEBSITE_FRAMES for n in fragments))
        self.assertLessEqual(sum(b-a for a,b in removed),892-608)

    def test_entire_silent_web_hold_between_instruments_is_removed(self):
        # A four-second web-only return after an instrument used to survive
        # untouched as the editor tried to reserve 2.5s on both sides.
        cuts=[dict(start_frame=450,end_frame=2700),dict(start_frame=2820,end_frame=3000)]
        cues=[[80.,85.,'previous sentence'],[94.35,98.,'next sentence']]
        removed=hm.website_pauses(cues,cuts,3300)
        self.assertIn((2700,2820),removed)
        self.assertEqual(hm.timeline_time(90.,removed),hm.timeline_time(94.,removed))
        hm.retime_cues(cues,removed)

    def test_narrated_website_keeps_voice_not_silent_padding(self):
        cuts=[dict(start_frame=0,end_frame=300),dict(start_frame=900,end_frame=1200)]
        cues=[[0.,5.,'first'],[16.,20.,'website explanation'],[30.35,33.,'next']]
        removed=hm.website_pauses(cues,cuts,1245)
        self.assertIn((300,round((16.-hm.CHAPTER_LEAD)*30)),removed)
        self.assertIn((math.ceil((20.+hm.SPEECH_TAIL)*30),900),removed)
        keep=hm.keep_ranges(1245,removed)
        web=[(max(a,300),min(b,900)) for a,b in keep if max(a,300)<min(b,900)]
        self.assertEqual(len(web),1)
        self.assertGreaterEqual(web[0][1]-web[0][0],hm.MIN_WEBSITE_FRAMES)
        retimed=hm.retime_cues(cues,removed)
        self.assertAlmostEqual(retimed[1][1]-retimed[1][0],4.)

    def test_exhausted_source_keeps_readable_web_instead_of_freeze(self):
        cuts=[dict(app='classic-a',start_frame=0,end_frame=150,source_start=.7),
              dict(app='classic-b',start_frame=165,end_frame=315,source_start=.7)]
        available={c['app']:(Path(c['app']+'.mp4'),6.4) for c in cuts}
        edited=hm.stabilize_website_gaps(cuts,available)
        self.assertEqual(len(edited),2)
        self.assertGreaterEqual(edited[1]['start_frame']-edited[0]['end_frame'],hm.MIN_WEBSITE_FRAMES)
        self.assertGreaterEqual(edited[0]['end_frame']-edited[0]['start_frame'],90)

    def test_original_tracks_survive_shortening(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);diag=folder/'diagnostics';diag.mkdir()
            for lang in hm.LANGS:
                (folder/f'ixi-history-demo-{lang}.srt').write_text('1\n00:00:00,000 --> 00:00:01,000\nfirst\n\n2\n00:00:06,000 --> 00:00:07,000\nsecond\n')
            originals=hm.preserve_tracks(hm.original_tracks(folder),diag)
            removed=[(60,150)]
            hm.write_montage_tracks(originals,folder,removed)
            for lang,original in zip(hm.LANGS,originals):
                self.assertEqual(hm.read_srt(original)[1][:2],[6.,7.])
                self.assertEqual(hm.read_srt(folder/f'ixi-history-demo-{lang}.srt')[1][:2],[3.,4.])
            self.assertEqual(hm.original_tracks(folder),originals)
    def test_actual_ffmpeg_edit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);root=p/'outputs';app=root/'lauki'/'run';(app/'diagnostics').mkdir(parents=True)
            (app/'diagnostics/landscape-layout.json').write_text(json.dumps({'layout':hm.NARRATED_LAYOUT}))
            clip=app/'Lauki-demo-hybrid.mp4'
            hm.ff('-f','lavfi','-i','color=blue:s=1920x1080:r=30','-t','26','-an','-c:v','libx264','-preset','ultrafast','-threads','3',clip)
            src=p/'history.mp4';dst=p/'edited.mp4';report=p/'report.json'
            hm.ff('-f','lavfi','-i','color=red:s=1920x1080:r=30','-f','lavfi','-i','sine=frequency=370:sample_rate=48000',
                '-t','14','-ac','2','-c:a','aac','-c:v','libx264','-preset','ultrafast','-threads','3',src)
            # Four seconds of website, then a short cutaway, then original closing picture.
            starts=[0,.2,.4,.6,7.8]+[8+i*.35 for i in range(16)]
            cues=[[x,x+.1,str(i)] for i,x in enumerate(starts)]
            real_ff=hm.ff
            shifted=[]
            def seek_one_frame_late(*args):
                # Simulate the real X11/MP4 seek rounding on the final website segment.
                if args[0]=='-ss' and args[3]==src and float(args[1])>0:
                    args=list(args);args[1]=f'{float(args[1])+1/hm.FPS:.6f}';shifted.append(True)
                real_ff(*args)
            with patch.dict(hm.PLAN,{4:[('lauki',.4,'detail')]},clear=True),patch.object(hm,'OPENING',[]),patch.dict(hm.GAP_PLAN,{},clear=True),patch.object(hm,'ff',side_effect=seek_one_frame_late):
                cuts=hm.montage(src,dst,cues,root,report)
            self.assertTrue(shifted)
            self.assertEqual(next(x for x in hm.probe(dst)['streams'] if x['codec_type']=='video')['nb_frames'],'420')
            self.assertEqual(len(cuts),1)
            self.assertEqual(hm.audio_hash(src),hm.audio_hash(dst))
            self.assertLess(abs(hm.duration(hm.probe(src))-hm.duration(hm.probe(dst))),.12)
            self.assertTrue(report.is_file())
    def test_real_mobile_short_history_clip_renders_with_stereo_sound(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);root=p/'outputs';diag=root/'history-clips'/'txalaparta'/'run'/'diagnostics';diag.mkdir(parents=True)
            vid=diag/'history-source.mkv'
            hm.ff('-f','lavfi','-i','color=blue:s=390x650:r=30',
                  '-f','lavfi','-i','sine=frequency=700:sample_rate=48000',
                  '-t','30','-ac','2','-c:a','pcm_s16le','-c:v','libx264','-preset','ultrafast','-threads','2',vid)
            (diag/'history-source.json').write_text(json.dumps({'source':'real-short-performance','narration':False,'duration':30.}))
            (diag/'browser-viewport.json').write_text(json.dumps({'width':390,'height':650,'touch':1}))
            src=p/'history.mp4';dst=p/'edited.mp4'
            hm.ff('-f','lavfi','-i','color=red:s=1920x1080:r=30',
                  '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','14',
                  '-c:a','aac','-c:v','libx264','-preset','ultrafast','-threads','3',src)
            starts=[0,.2,.4,.6,7.8]+[8+i*.35 for i in range(16)]
            cues=[[x,x+.1,str(i)] for i,x in enumerate(starts)]
            with patch.dict(hm.PLAN,{4:[('txalaparta',.4,'full')]},clear=True),patch.object(hm,'OPENING',[]):
                self.assertEqual(hm.latest_demo(root,'txalaparta')[0],vid)
                cuts=hm.montage(src,dst,cues,root,p/'report.json',strict_audio=True)
            self.assertEqual(cuts[0]['app'],'txalaparta')
            self.assertEqual(cuts[0]['app_audio_status'],'mixed')
            self.assertGreater(cuts[0]['app_audio_seconds'],5.)
            meta=hm.probe(dst)
            self.assertEqual(next(x for x in meta['streams'] if x['codec_type']=='audio')['channels'],2)

    def test_intro_replaces_first_frame_and_keeps_original_audio(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);root=p/'outputs';cache=root/hm.CLASSIC_CACHE;cache.mkdir(parents=True)
            site=cache/hm.classic_clip_name('ixi-home');src=p/'history.mp4';dst=p/'edited.mp4'
            hm.ff('-f','lavfi','-i','color=blue:s=1920x1080:r=30','-t','12','-an',
                  '-c:v','libx264','-preset','ultrafast','-threads','3',site)
            hm.ff('-f','lavfi','-i','color=red:s=1920x1080:r=30',
                  '-f','lavfi','-i','sine=frequency=370:sample_rate=48000',
                  '-t','14','-ac','2','-c:a','aac','-c:v','libx264','-preset','ultrafast','-threads','3',src)
            cues=[[0,4,'intro']]+[[4.2+i*.4,4.3+i*.4,str(i)] for i in range(20)]
            with patch.dict(hm.PLAN,{},clear=True),patch.object(hm,'OPENING',[]):
                cuts=hm.montage(src,dst,cues,root,p/'report.json')
            self.assertEqual(cuts[0]['app'],'site-ixi-home')
            rgb=subprocess.check_output(['ffmpeg','-v','error','-ss','0.2','-i',str(dst),
                '-frames:v','1','-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
            self.assertGreater(rgb[2],rgb[0])
            self.assertEqual(hm.audio_hash(src),hm.audio_hash(dst))
            report=json.loads((p/'report.json').read_text())
            self.assertTrue(report['closing_url_repositioned'])
            frame=subprocess.check_output(['ffmpeg','-v','error','-ss','10','-i',str(dst),
                '-frames:v','1','-vf','format=gray','-pix_fmt','gray','-f','rawvideo','-threads','1','-'])
            # White card, original orange logo, black flat URL (no website).
            self.assertGreater(sum(v>240 for v in frame), len(frame)*.90)
            black=[j//1920 for j,v in enumerate(frame) if v<45]
            self.assertGreater(len(black),100)
            self.assertGreaterEqual(min(black),638)
            self.assertLess(max(black),710)
            self.assertIn('plain black URL',report['closing_card'])

    def test_empty_classic_caches_are_not_reused(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/hm.CLASSIC_CACHE;folder.mkdir()
            for slug in ('crystals','viruses'):
                (folder/(slug+'.mp4')).touch()
                self.assertIsNone(hm.latest_demo(root,'classic-'+slug))
                new=folder/hm.classic_clip_name(slug);new.touch()
                meta={'streams':[{'codec_type':'video','width':1920,'height':1080},
                                 {'codec_type':'audio','channels':2}],'format':{'duration':'20'}}
                with patch.object(hm,'probe',return_value=meta):
                    source=hm.latest_demo(root,'classic-'+slug)
                self.assertEqual(source[0],new)

    def test_archive_has_no_invented_audio(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/hm.CLASSIC_CACHE;folder.mkdir()
            (folder/'ixiquarks.mp4').touch()  # obsolete static screenshot
            (folder/'ixiquarks-motion-v2.mp4').touch()  # obsolete full-height enlargement
            self.assertIsNone(hm.latest_demo(root,'classic-ixiquarks'))
            new=folder/hm.classic_clip_name('ixiquarks');new.touch()
            cover=folder/hm.classic_clip_name('sonic-writing');cover.touch()
            meta={'streams':[{'codec_type':'video','width':1920,'height':1080},
                             {'codec_type':'audio','channels':2}],'format':{'duration':'20'}}
            with patch.object(hm,'probe',return_value=meta):
                source=hm.latest_demo(root,'classic-ixiquarks')
                book=hm.latest_demo(root,'site-sonic-writing')
            self.assertEqual(source[0],new)
            self.assertEqual(source[3],[])
            self.assertEqual(book[3],[])

    def test_narrated_demo_never_mixed_without_clean_stem(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);run=root/'slicer'/'run';diag=run/'diagnostics';diag.mkdir(parents=True)
            vid=run/'Slicer-demo-hybrid.mp4';vid.touch()
            (diag/'landscape-layout.json').write_text(json.dumps({'layout':hm.NARRATED_LAYOUT}))
            (run/'Slicer-demo-en.srt').write_text('1\n00:00:00,000 --> 00:00:01,000\nvoice\n')
            meta={'streams':[{'codec_type':'video','width':1920,'height':1080},
                             {'codec_type':'audio','channels':2}],'format':{'duration':'40'}}
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(0.,40.)]):
                self.assertEqual(hm.latest_demo(root,'slicer'),(vid,40.,None,[]))
                stem=diag/'app-audio.m4a';stem.touch()
                self.assertEqual(hm.latest_demo(root,'slicer'),(vid,40.,stem,[(0.,40.)]))

    def test_older_same_run_clean_picture_pair_preferred_to_latest_silent_picture(self):
        import os
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            old=root/'lauki'/'old';new=root/'lauki'/'new'
            for i,run in enumerate((old,new)):
                diag=run/'diagnostics';diag.mkdir(parents=True)
                (diag/'landscape-layout.json').write_text(json.dumps({'layout':hm.NARRATED_LAYOUT}))
                vid=run/'Lauki-demo-hybrid.mp4';vid.touch()
                os.utime(vid,(i+1,i+1))
            old_video=old/'Lauki-demo-hybrid.mp4';new_video=new/'Lauki-demo-hybrid.mp4'
            stem=old/'diagnostics/app-audio.m4a';stem.touch()
            meta={'streams':[{'codec_type':'video','width':1920,'height':1080},
                             {'codec_type':'audio','channels':2}],'format':{'duration':'40'}}
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(1.,39.)]):
                self.assertEqual(hm.latest_demo(root,'lauki'),(old_video,40.,stem,[(0.,40.)]))
                raw=new/'capture.mkv';raw.touch()
                self.assertEqual(hm.latest_demo(root,'lauki'),(new_video,40.,raw,[(0.,40.)]))
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[]):
                self.assertEqual(hm.latest_demo(root,'lauki'),(new_video,40.,None,[]))

    def test_audio_activity_and_presence_under_speech(self):
        import math
        import wave
        from array import array
        from engine.history_audio import audio_activity,closest_offset,write_bed
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);clip=p/'app.wav';bed=p/'bed.wav'
            hm.ff('-f','lavfi','-i','sine=frequency=700:sample_rate=48000',
                '-af',"volume='if(between(t,3,7),1,0)':eval=frame",'-t','9','-ac','2',clip)
            active=audio_activity(clip)
            offset=closest_offset(0.,9.,3.,active,0.,6.)
            self.assertGreaterEqual(offset,2.5)
            self.assertLessEqual(offset,4.0)
            cut=dict(start_frame=0,end_frame=120,source_start=3.,audio_source=str(clip),audio_intervals=[(0.,9.)])
            write_bed(bed,[cut],[[.4,1.8,'voice']],5,30)
            self.assertEqual(cut['app_audio_status'],'mixed')
            self.assertAlmostEqual(cut['app_audio_seconds'],4.,places=2)
            with wave.open(str(bed)) as f:pcm=array('h',f.readframes(f.getnframes()))
            def db(a,b):
                values=pcm[int(a*96000):int(b*96000)]
                return 20*math.log10(math.sqrt(sum(x*x for x in values)/len(values))/32768)
            spoken=db(.9,1.5);gap=db(2.5,3.3)
            self.assertAlmostEqual(gap-spoken,5.,delta=.35)
            self.assertGreater(spoken,-28.)
            silent=dict(start_frame=0,end_frame=120,source_start=0.,audio_source=None,audio_intervals=[])
            write_bed(bed,[silent],[],5,30)
            self.assertEqual(silent['app_audio_status'],'no-clean-source')

    def test_short_clean_history_clip_and_exclusion_of_social_videos(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);app='txalaparta'
            diag=root/'history-clips'/app/'run'/'diagnostics';diag.mkdir(parents=True)
            vid=diag/'history-source.mkv';vid.touch()
            marker=diag/'history-source.json'
            marker.write_text(json.dumps({'source':'real-short-performance','narration':False,'duration':40.}))
            viewport=diag/'browser-viewport.json'
            viewport.write_text(json.dumps({'width':390,'height':650,'touch':1}))
            meta={'streams':[{'codec_type':'video','width':390,'height':650},
                             {'codec_type':'audio','channels':2}],'format':{'duration':'40'}}
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(8.,30.)]):
                self.assertEqual(hm.latest_demo(root,app),(vid,40.,vid,[(0.,40.)]))
                viewport.unlink()
                self.assertIsNone(hm.latest_demo(root,app))
            viewport.write_text(json.dumps({'width':390,'height':650,'touch':1}))
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(0.,3.),(35.,40.)]):
                self.assertIsNone(hm.latest_demo(root,app))
            marker.unlink()
            run=root/'vertical'/app/'run';d=run/'diagnostics';d.mkdir(parents=True)
            portrait=run/'Txalaparta-vertical.mp4';portrait.touch()
            (d/'Txalaparta-vertical-en.srt').touch();(d/'ffprobe.json').touch()
            (d/'browser-viewport.json').write_text(viewport.read_text())
            meta['streams'][0].update(width=1080,height=1920)
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(8.,30.)]):
                self.assertIsNone(hm.latest_demo(root,app))
                # Instagram is never used, even with no narration and valid mobile diagnostics.
                for name in ('lauki','slicer','grainbox','spindrum','stocksynth','clinamen','fishtank','ixilang'):
                    folder=root/'vertical'/name/'run'
                    folder.mkdir(parents=True)
                    (folder/(name+'-vertical.mp4')).touch()
                    self.assertIsNone(hm.latest_demo(root,name))

    def test_dedicated_non_mobile_takes_must_be_landscape_full_window(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for slug in ('lauki','ixilang'):
                diag=root/'history-clips'/slug/'run'/'diagnostics';diag.mkdir(parents=True)
                vid=diag/'history-source.mkv';vid.touch()
                (diag/'history-source.json').write_text(json.dumps({'source':'real-short-performance','narration':False,'duration':40.}))
                meta={'streams':[{'codec_type':'video','width':390,'height':650},
                                 {'codec_type':'audio','channels':2}],'format':{'duration':'40'}}
                with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(8.,30.)]):
                    self.assertIsNone(hm.latest_demo(root,slug))
                    meta['streams'][0].update(width=1280,height=720)
                    self.assertEqual(hm.latest_demo(root,slug),(vid,40.,vid,[(0.,40.)]))

    def test_txalaparta_only_uses_verified_mobile_recordings(self):
        import os
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);base=root/'txalaparta'
            for i,layout in enumerate(('phone','desktop')):
                run=base/layout;diag=run/'diagnostics';diag.mkdir(parents=True)
                (diag/'landscape-layout.json').write_text(json.dumps({'layout':hm.NARRATED_LAYOUT}))
                vid=run/'Txalaparta-demo-hybrid.mp4';vid.touch();os.utime(vid,(i+1,i+1))
                viewport={'width':390,'height':844,'touch':1} if layout=='phone' else {'width':1024,'height':600,'touch':0}
                (diag/'browser-viewport.json').write_text(json.dumps(viewport))
                (diag/'app-audio.m4a').touch()
            meta={'streams':[{'codec_type':'video','width':1920,'height':1080},
                             {'codec_type':'audio','channels':2}],'format':{'duration':'40'}}
            with patch.object(hm,'probe',return_value=meta),patch.object(hm,'audio_activity',return_value=[(0.,40.)]):
                self.assertEqual(hm.latest_demo(root,'txalaparta')[0],base/'phone/Txalaparta-demo-hybrid.mp4')
                (base/'phone/diagnostics/browser-viewport.json').unlink()
                self.assertIsNone(hm.latest_demo(root,'txalaparta'))

    def test_audio_status_reports_only_missing_modern_apps(self):
        import io
        from contextlib import redirect_stdout
        with tempfile.TemporaryDirectory() as t, patch.dict(hm.PLAN,{14:[('lauki',.3,'full'),('slicer',.5,'full'),('classic-tree',.5,'full')]},clear=True):
            def demo(root,app):
                return (Path('lauki.mp4'),40.,Path('app-audio.m4a'),[(0.,40.)]) if app=='lauki' else None
            with patch.object(hm,'latest_demo',side_effect=demo),redirect_stdout(io.StringIO()) as out:
                self.assertEqual(hm.history_audio_status(Path(t)),['slicer'])
            self.assertIn('./record-demo.sh slicer',out.getvalue())
            self.assertNotIn('./record-demo.sh lauki',out.getvalue())

    def test_slicer_prefers_real_grey_gesture(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'Slicer-demo-hybrid.mp4'
            path.with_name('Slicer-demo-en.srt').write_text(
                '1\n00:00:20,000 --> 00:00:22,000\nThe white control node changes the slices.\n\n'
                '2\n00:00:40,000 --> 00:00:44,000\nThe grey node controls pitch.\n')
            cues=[[i*15,i*15+5,str(i)] for i in range(21)]
            available={'slicer':(path,100.,None,[])}
            cuts=hm.plan_cuts(cues,315,available)
            self.assertEqual(len(cuts),1)
            self.assertAlmostEqual(cuts[0]['source_start'],39.78)
            self.assertEqual(cuts[0]['scene'],15)

    def test_old_master_uses_legacy_chapter_order(self):
        cues=[[i*15,i*15+5,str(i)] for i in range(21)]
        cues[14][2]='Rebuilt in C++/JUCE for Windows, macOS and Linux'
        available={slug:(Path(slug+'.mp4'),85) for slug in ('slicer','ixilang','classic-tree','txalaparta')}
        cuts=hm.plan_cuts(cues,315,available)
        self.assertEqual({x['app']:x['scene'] for x in cuts},
                         {'ixilang':8,'slicer':16,'classic-tree':17,'txalaparta':18})

    def test_audio_bed(self):
        import wave
        from array import array
        from engine.history_audio import gaps,closest_offset,write_bed
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);clip=p/'app.wav';bed=p/'bed.wav'
            hm.ff('-f','lavfi','-i','sine=frequency=700:sample_rate=48000','-t','8','-ac','2',clip)
            safe=gaps([[2,4,'voice']],8)
            offset=closest_offset(2,8,2,safe,0,6)
            self.assertTrue(offset>=4.35)
            cut=dict(start_frame=30,end_frame=150,source_start=0,audio_source=str(clip),audio_intervals=[(0,1.65),(4.35,8)])
            written=write_bed(bed,[cut],[[1,2.7,'history speech']],7,30)
            self.assertAlmostEqual(written,1.65,places=2)
            with wave.open(str(bed)) as f:
                self.assertEqual(f.getnchannels(),2)
                self.assertEqual(f.getnframes(),7*48000)
                pcm=array('h',f.readframes(f.getnframes()))
            self.assertTrue(any(pcm[48000*2:2*48000*2]))
            self.assertFalse(any(pcm[3*48000*2:]))
    def test_mixed_montage(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);root=p/'outputs';app=root/hm.CLASSIC_CACHE;app.mkdir(parents=True)
            clip=app/'tree.mp4';src=p/'history.mp4';dst=p/'edited.mp4'
            for path,color,freq,seconds in [(clip,'blue',700,12),(src,'red',370,28)]:
                hm.ff('-f','lavfi','-i','color='+color+':s=1920x1080:r=30','-f','lavfi','-i',f'sine=frequency={freq}:sample_rate=48000',
                    '-t',str(seconds),'-ac','2','-c:a','aac','-c:v','libx264','-preset','ultrafast','-threads','3',path)
            starts=[0,.2,3.8,8.5,17]+[17.2+i*.35 for i in range(16)]
            cues=[[x,x+.1,str(i)] for i,x in enumerate(starts)]
            with patch.dict(hm.PLAN,{4:[('classic-tree',.4,'detail')]},clear=True),patch.object(hm,'OPENING',[]),patch.dict(hm.GAP_PLAN,{},clear=True):
                hm.montage(src,dst,cues,root,p/'report.json')
            self.assertNotEqual(hm.audio_hash(src),hm.audio_hash(dst))
            report=json.loads((p/'report.json').read_text())
            self.assertGreater(report['seconds_of_app_audio'],5)
            self.assertEqual(report['apps_without_audible_audio'],[])
            self.assertEqual(report['cuts'][0]['app_audio_status'],'mixed')
            self.assertGreater(sum(b-a for a,b in report['removed_pauses']),30)
            self.assertLess(hm.duration(hm.probe(dst)),27)
            self.assertTrue(all(x['end_frame']-x['start_frame']>=hm.MIN_WEBSITE_FRAMES for x in report['website_shots']))
            self.assertAlmostEqual(hm.duration(hm.probe(dst)),report['output_duration'],delta=.12)
            self.assertEqual(next(x for x in hm.probe(dst)['streams'] if x['codec_type']=='audio')['channels'],2)
if __name__=='__main__':unittest.main()
