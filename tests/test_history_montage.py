import json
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
        available={slug:(Path(slug+'.mp4'),85) for shots in [hm.OPENING,*hm.PLAN.values(),*hm.GAP_PLAN.values()] for slug,_,_ in shots}
        cuts=hm.plan_cuts(cues,315,available)
        self.assertGreaterEqual(len(cuts),36)
        opening=[c for c in cuts if c['scene']==1]
        self.assertEqual(len(opening),len(hm.OPENING))
        self.assertGreaterEqual(opening[0]['start_frame'],round(cues[0][1]*30))
        self.assertLessEqual(opening[-1]['end_frame'],900)
        self.assertTrue(all(c['start_frame']>=round(cues[c['scene']-1][1]*30) for c in cuts if c['scene'] in hm.GAP_PLAN))
        self.assertTrue(any(c['view']=='detail' for c in cuts))
        self.assertTrue(all(c['start_frame']>=round(cues[c['scene']-1][0]*30)+45 for c in cuts if c['scene']!=18))
        self.assertTrue(all(c['app'].startswith('classic-') for c in cuts if c['scene']<14))
        self.assertFalse(any('fishtank' in c['app'] for c in cuts))
        self.assertEqual(sum(c['app']=='lauki' for c in cuts),1)
        principal={'classic-'+s for s in ('spindrum','lauki','grainbox','slicer','picker','connector','ixiquarks')}
        self.assertTrue(principal <= {c['app'] for c in opening})
        self.assertTrue(any(c['app']=='classic-ixiquarks' and c['scene']==7 for c in cuts))
        self.assertTrue(any(c['app']=='classic-funboxes' for c in cuts))
        self.assertTrue(all(c['scene']<14 for c in opening))
        self.assertTrue(all(a['end_frame']<=b['start_frame'] for a,b in zip(cuts,cuts[1:])))
        self.assertTrue(all(c['end_frame']<309*30 for c in cuts))
        self.assertEqual(hm.plan_cuts(cues,315,{}),[])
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
    def test_archive_has_no_invented_audio(self):
        from engine.history_classics import archive_url
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);folder=root/'history-classics';folder.mkdir()
            (folder/'ixiquarks.mp4').touch()
            meta={'streams':[{'codec_type':'video','width':1920,'height':1080}],'format':{'duration':'20'}}
            with patch.object(hm,'probe',return_value=meta):
                source=hm.latest_demo(root,'classic-ixiquarks')
            self.assertEqual(source[3],[])
            with patch.dict('os.environ',{'IXI_CLASSIC_WEB_ROOT':str(root)}):
                self.assertEqual(archive_url('ixiquarks'),(root.parent/'content/scrshots/ixiQuarks.jpg').as_uri())
            with patch.dict('os.environ',{'IXI_CLASSIC_WEB_ROOT':'https://www.ixi-audio.net/classic-web-port/'}):
                self.assertEqual(archive_url('ixiquarks'),'https://www.ixi-audio.net/content/scrshots/ixiQuarks.jpg')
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
            p=Path(t);root=p/'outputs';app=root/'history-classics';app.mkdir(parents=True)
            clip=app/'tree.mp4';src=p/'history.mp4';dst=p/'edited.mp4'
            for path,color,freq,seconds in [(clip,'blue',700,12),(src,'red',370,14)]:
                hm.ff('-f','lavfi','-i','color='+color+':s=1920x1080:r=30','-f','lavfi','-i',f'sine=frequency={freq}:sample_rate=48000',
                    '-t',str(seconds),'-ac','2','-c:a','aac','-c:v','libx264','-preset','ultrafast','-threads','3',path)
            starts=[0,.2,.4,.6,7.8]+[8+i*.35 for i in range(16)]
            cues=[[x,x+.1,str(i)] for i,x in enumerate(starts)]
            with patch.dict(hm.PLAN,{4:[('classic-tree',.4,'detail')]},clear=True),patch.object(hm,'OPENING',[]),patch.dict(hm.GAP_PLAN,{},clear=True):
                hm.montage(src,dst,cues,root,p/'report.json')
            self.assertNotEqual(hm.audio_hash(src),hm.audio_hash(dst))
            self.assertGreater(json.loads((p/'report.json').read_text())['seconds_of_app_audio'],3)
            self.assertEqual(next(x for x in hm.probe(dst)['streams'] if x['codec_type']=='audio')['channels'],2)
if __name__=='__main__':unittest.main()
