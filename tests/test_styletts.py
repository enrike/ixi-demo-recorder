import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave
from engine.narration import PreparedSpeech, standard_synth

class BatchVoice:
    def __init__(self):self.calls=[]
    def batch(self,items):
        self.calls.append(list(items))
        for _,path in self.calls[-1]:
            with wave.open(str(path),'wb') as w:
                w.setparams((1,2,16000,0,'NONE','not compressed'))
                w.writeframes(b'\x00\x01'*16000)
    def __call__(self,*args):raise AssertionError('Expected batch')

class StyleTTSTests(unittest.TestCase):
    def test_prepare_once(self):
        with tempfile.TemporaryDirectory() as t:
            voice=BatchVoice()
            prepared=PreparedSpeech(voice,Path(t),'eu')
            prepared.prepare_many(['Kaixo.','Agur.','Kaixo.'])
            self.assertEqual(prepared.prepare('Agur.'),1)
            self.assertEqual(len(voice.calls),1)
            self.assertEqual(len(voice.calls[0]),2)
    @patch('engine.narration.StyleTTS')
    def test_opt_in(self, style):
        with patch.dict(os.environ,{'IXI_BASQUE_ENGINE':'styletts2','IXI_STYLETTS_SPEAKER':'antton'}):
            synth,credit=standard_synth('eu')
        style.assert_called_once_with(speaker='antton')
        synth.check.assert_called_once()
        self.assertIn('Antton',credit)
    @patch('engine.narration.aholab_synth')
    def test_default(self,aholab):
        with patch.dict(os.environ,{},clear=True):standard_synth('eu')
        aholab.assert_called_once()

if __name__=='__main__':unittest.main()
