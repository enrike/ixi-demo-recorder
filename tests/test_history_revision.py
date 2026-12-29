import tempfile
from pathlib import Path
import unittest
import wave
from array import array

from apps.ixi_history import C06,C09,C10,TRANSLATIONS
from engine import history_revision as hr
from engine.captions import stamp,read_srt


class HistoryRevisionTests(unittest.TestCase):
    def test_replaces_only_changed_sentences_and_keeps_real_picture(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);master=p/'original.mp4';diag=p/'diagnostics'
            hr.ffmpeg('-y','-f','lavfi','-i','color=blue:s=320x180:r=2',
                      '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','105','-c:v','libx264',
                      '-preset','ultrafast','-c:a','aac',master)
            originals=[]
            for lang in ('en','es','is','eu'):
                track=p/(lang+'.srt');originals.append(track)
                lines=[]
                for i in range(21):
                    text=(C10 if i==9 else hr.OLD_WORDS.get(i,'unchanged')) if lang=='en' else 'old translation'
                    lines.append(f'{i+1}\n{stamp(i*5+.2)} --> {stamp(i*5+1.4)}\n{text}\n')
                track.write_text('\n'.join(lines))
            spoken=[]
            def synth(text,path):
                spoken.append(text)
                with wave.open(str(path),'wb') as f:
                    f.setparams((1,2,24000,0,'NONE','not compressed'))
                    f.writeframes(array('h',[500,-500]*18000).tobytes())
            source,tracks=hr.revise_history_master(master,originals,diag,synth=synth)
            self.assertEqual(hr.video_hash(source),hr.video_hash(master))
            self.assertEqual(len(spoken),3)
            self.assertIn('chalaparta',spoken[-1])
            self.assertNotIn('txalaparta',spoken[-1])
            self.assertTrue(hr.current_history_pronunciation(diag))
            for lang,original,track in zip(('en','es','is','eu'),originals,tracks):
                old,new=read_srt(original),read_srt(track)
                for i in range(21):
                    if i not in (5,8,9):self.assertEqual(old[i],new[i])
                self.assertEqual(new[9][2],old[9][2])
                self.assertGreater(new[5][1],old[5][1])
                self.assertLess(new[8][1],new[9][0])
                for i,text in [(5,C06),(8,C09)]:
                    self.assertEqual(new[i][2],text if lang=='en' else TRANSLATIONS[text][('es','is','eu').index(lang)])
            self.assertEqual(hr.revise_history_master(source,tracks,diag),(source,tracks))
            # Existing master with the revised workshop/OSC wording but no
            # pronunciation marker requires just the Txalaparta sentence.
            (diag/hr.PRONUNCIATION_FILE).unlink()
            spoken.clear()
            new_diag=p/'pronunciation-only'/'diagnostics'
            _,new_tracks=hr.revise_history_master(source,tracks,new_diag,synth=synth)
            self.assertEqual(len(spoken),1)
            self.assertIn('chalaparta',spoken[0])
            self.assertEqual(read_srt(new_tracks[0])[9][2],C10)
            self.assertTrue(hr.current_history_pronunciation(new_diag))



if __name__=='__main__':unittest.main()
