import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from engine import history_montage as hm

class HistoryMontageTests(unittest.TestCase):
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
        self.assertTrue(all(c['start_frame']>=round(cues[c['scene']-1][0]*30)+45 for c in cuts))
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
if __name__=='__main__':unittest.main()
