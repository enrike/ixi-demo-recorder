"""Offline recovery of a near-complete, disconnected history capture."""
import ast
import json
from pathlib import Path
import tempfile
import unittest
import subprocess as sp

from engine.history_policy import write_history_policy
from engine.history_recovery import recover_late_history, partial_cues, frame_count, ff

ERROR="File apps/ixi_history.py, in perform\n self.begin('20-platforms', C15); self.body(...)\nPage.goto: net::ERR_INTERNET_DISCONNECTED"
MESSAGES=[f'Scene {i}' for i in range(1,22)]


class HistoryRecoveryTests(unittest.TestCase):
    def test_actual_late_capture_recovered_from_real_frames(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);raw=p/'partial-capture.mkv'
            write_history_policy(p)
            # Distinct known pixels from completed chapters 14 (home) and
            # 15 (software), then a black simulated error page at chapter 20.
            ff('-f','lavfi','-i','color=red:s=160x90:r=30:d=19.5',
               '-vf',"drawbox=c=blue:t=fill:enable='gte(t,13)*lt(t,14)',drawbox=c=green:t=fill:enable='gte(t,14)*lt(t,15)',drawbox=c=black:t=fill:enable='gte(t,19)'",
               '-c:v','libx264','-preset','ultrafast','-threads','2',raw)
            # Old captures may have no SRT if scene 20 had zero duration.
            (p/'scene-audio-partial.json').write_text(json.dumps(
                [{'start':i,'end':i+1,'caption':MESSAGES[i]} for i in range(19)]))
            original=raw.stat().st_size
            result,cues=recover_late_history(raw,p,'ixi-history-demo',MESSAGES,ERROR)
            self.assertEqual(raw.stat().st_size,original)
            self.assertEqual([x[2] for x in cues],MESSAGES)
            self.assertEqual(cues[-2][:2],[19.,32.])
            self.assertEqual(cues[-1][:2],[32.,42.])
            self.assertEqual(frame_count(result),42*30)
            def rgb(time):
                return sp.check_output(['ffmpeg','-v','error','-ss',str(time),'-i',str(result),
                    '-frames:v','1','-vf','scale=1:1,format=rgb24','-f','rawvideo','-'])
            r,g,b=rgb(20);self.assertGreater(g,max(r,b)+50)
            r,g,b=rgb(33);self.assertGreater(b,max(r,g)+100)
            audio=sp.check_output(['ffmpeg','-v','error','-i',str(result),'-map','0:a:0','-t','1','-f','s16le','-'])
            self.assertTrue(audio);self.assertFalse(any(audio))

    def test_incomplete_prefix_and_wrong_script_are_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)
            (p/'partial-cues.json').write_text(json.dumps([[i,i+1,MESSAGES[i]] for i in range(18)]))
            with self.assertRaisesRegex(ValueError,'first 19'):
                partial_cues(p,'history',MESSAGES)

    def test_new_credit_keeps_all_twenty_completed_scenes(self):
        from apps.ixi_history import C02B
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);messages=MESSAGES[:2]+[C02B]+MESSAGES[2:]
            (p/'partial-cues.json').write_text(json.dumps([[i,i+1,messages[i]] for i in range(20)]))
            self.assertEqual([cue[2] for cue in partial_cues(p,'history',messages)],messages[:20])

    def test_future_closing_is_offline(self):
        source=Path(__file__).resolve().parents[1]/'apps/ixi_history.py'
        tree=ast.parse(source.read_text())
        method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='perform')
        current=None;calls={}
        for statement in method.body:
            call=statement.value
            if call.func.attr=='begin':
                current=call.args[0].value;calls[current]=[]
            else:calls[current].append(call.func.attr)
        for name in ('20-platforms','21-link'):
            self.assertIn('show_closing_view',calls[name])
            self.assertNotIn('navigate',calls[name])
            self.assertNotIn('body',calls[name])


if __name__=='__main__':unittest.main()
