import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from engine import history_montage as hm

class HistoryMontageTests(unittest.TestCase):
    def test_plan(self):
        cues=[[i*15,i*15+5,str(i)] for i in range(21)]
        available={slug:(Path(slug+'.mp4'),85) for shots in hm.PLAN.values() for slug,_,_ in shots}
        cuts=hm.plan_cuts(cues,315,available)
        self.assertGreaterEqual(len(cuts),16)
        self.assertTrue(any(c['view']=='detail' for c in cuts))
        self.assertTrue(all(c['start_frame']>=round(cues[c['scene']-1][0]*30)+60 for c in cuts))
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
            with patch.dict(hm.PLAN,{4:[('lauki',.4,'detail')]},clear=True):
                cuts=hm.montage(src,dst,cues,root,report)
            self.assertEqual(len(cuts),1)
            self.assertEqual(hm.audio_hash(src),hm.audio_hash(dst))
            self.assertLess(abs(hm.duration(hm.probe(src))-hm.duration(hm.probe(dst))),.12)
            self.assertTrue(report.is_file())
if __name__=='__main__':unittest.main()
