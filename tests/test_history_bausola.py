import json
from pathlib import Path
import tempfile
import unittest
import wave
from array import array

from apps.ixi_history import C02,C02B,C03,TRANSLATIONS,IxiHistoryRecorder
from engine import history_bausola as hb, history_montage as hm
from engine.captions import stamp,read_srt


class BausolaTests(unittest.TestCase):
    def test_insert_shifts_only_later_cues_and_never_resynthesizes_old_voice(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);source=p/'source.mp4';diag=p/'diagnostics'
            hb.ffmpeg('-y','-f','lavfi','-i','color=blue:s=320x180:r=30',
                      '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','44','-c:v','libx264',
                      '-preset','ultrafast','-c:a','aac',source)
            tracks=[]
            for i,lang in enumerate(('en','es','is','eu')):
                cues=[[n*2+.2,n*2+1.4,str(n)] for n in range(21)]
                cues[1][2]=C02 if i==0 else TRANSLATIONS[C02][i-1]
                cues[2][2]=C03 if i==0 else TRANSLATIONS[C03][i-1]
                path=p/(lang+'.srt');tracks.append(path)
                path.write_text('\n'.join(f'{j}\n{stamp(a)} --> {stamp(b)}\n{text}\n' for j,(a,b,text) in enumerate(cues,1)))
            originals=[read_srt(path) for path in tracks]
            spoken=[]
            def synth(text,path):
                spoken.append(text)
                with wave.open(str(path),'wb') as wav:
                    wav.setparams((1,2,24000,0,'NONE','not compressed'))
                    wav.writeframes(array('h',[500,-500]*36000).tobytes())
            new,updated=hb.insert_credit(source,tracks,diag,synth=synth)
            self.assertEqual(spoken,[C02B])
            report=json.loads((diag/'history-bausola.json').read_text())
            shift=report['added_frames']/30
            for i,(before,after) in enumerate(zip(originals,updated)):
                after=read_srt(after)
                self.assertEqual(len(after),22)
                self.assertEqual(after[:2],before[:2])
                self.assertEqual(after[2][2],C02B if i==0 else TRANSLATIONS[C02B][i-1])
                self.assertLessEqual(after[1][1],after[2][0]);self.assertLessEqual(after[2][1],after[3][0])
                for old,current in zip(before[2:],after[3:]):
                    self.assertAlmostEqual(current[0]-old[0],shift,places=3)
                    self.assertAlmostEqual(current[1]-old[1],shift,places=3)
                    self.assertEqual(current[2],old[2])
            self.assertEqual(hb.insert_credit(new,updated,diag,synth=synth),(new,updated))
            self.assertEqual(spoken,[C02B])
            self.assertAlmostEqual(hb.media_duration(new),44+shift,places=1)
            self.assertEqual([read_srt(path) for path in tracks],originals)
            # The master contains only real original blue frames, including the temporary insertion.
            def pixel(t):
                return hb.ffmpeg('-ss',t,'-i',new,'-frames:v','1','-vf','crop=2:2:0:0','-pix_fmt','rgb24','-f','rawvideo','-')[:3]
            self.assertLess(pixel(.5)[0],20)
            self.assertLess(pixel(report['speech_start']+.2)[0],20)
            self.assertLess(pixel(10+shift)[0],20)

    def test_montage_does_not_cover_new_credit_or_shift_chapter_numbers(self):
        old=[[n*15,n*15+5,str(n)] for n in range(21)]
        new=old[:2]+[[22,35,C02B]]+[[a+15,b+15,text] for a,b,text in old[2:]]
        available={slug:(Path(slug+'.mp4'),60,None,[]) for shots in [hm.INTRO_SITE,hm.OPENING,*hm.PLAN.values()] for slug,_,_ in shots}
        available['site-dru']=(Path('dru.mp4'),32,None,[])
        cuts=hm.stabilize_website_gaps(hm.plan_cuts(new,330,available),available)
        lo,hi=hb.credit_bounds(new)
        dru=next(c for c in cuts if c['app']=='site-dru')
        self.assertLessEqual(dru['start_frame'],lo);self.assertGreaterEqual(dru['end_frame'],hi)
        self.assertFalse(any(c['app']!='site-dru' and c['start_frame']<hi and c['end_frame']>lo for c in cuts))
        self.assertTrue(any(c['scene']==15 and c['app']=='slicer' for c in cuts))
        self.assertEqual(hb.chapter_cues(new)[14][2],old[14][2])
        self.assertEqual(hb.chapter_cues(old),old)

    def test_metadata_is_idempotent_and_fresh_description_credits_david(self):
        before='Founded by Enrike Hurtado and Thor Magnusson. More text.\nhttps://www.ixi-audio.net/\n'
        after=hb.update_metadata(before)
        self.assertIn('David Bausola',after);self.assertIn(hb.DRU_URL,after);self.assertIn(hb.ARCHIVE_URL,after)
        self.assertEqual(hb.update_metadata(after),after)
        self.assertIn('David Bausola',IxiHistoryRecorder.description)
        self.assertEqual(len(TRANSLATIONS),22)

if __name__=='__main__':unittest.main()
