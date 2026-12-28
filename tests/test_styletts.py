import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave
from engine.narration import PreparedSpeech, standard_synth
from engine.styletts import FILES, MODEL_DIR, StyleTTS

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
    def test_published_config_path(self):
        self.assertEqual(FILES['config_basque_multispeaker_phoneme_wavlm.yml'],
                         MODEL_DIR/'config_basque_multispeaker_phoneme_wavlm_800_2nd_normal.yml')
        self.assertEqual(set(FILES),{'config_basque_multispeaker_phoneme_wavlm.yml',
                                    'epoch_2nd_00030.pth','epoch_00200.pth','step_4000000.t7',
                                    'sample_maider.wav','sample_antton.wav'})
    def test_cached_batch_without_model(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);synth=StyleTTS(root,'maider')
            text='Kaixo.';clip=synth.cue_path(text)
            clip.parent.mkdir(parents=True)
            BatchVoice().batch([(text,clip)])
            synth.check(allow_cached=True)
            out=root/'copy.wav'
            synth(text,out)
            self.assertEqual(clip.read_bytes(),out.read_bytes())
            with self.assertRaisesRegex(ValueError,'not installed'):
                synth('Agur.',root/'missing.wav')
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
        synth.check.assert_called_once_with(allow_cached=True)
        self.assertIn('Antton',credit)
    @patch('engine.narration.StyleTTS')
    def test_default(self,style):
        with patch.dict(os.environ,{},clear=True):
            synth,credit=standard_synth('eu')
        style.assert_called_once_with(speaker='maider')
        synth.check.assert_called_once_with(allow_cached=True)
        self.assertIn('Maider',credit)
    @patch('engine.narration.aholab_synth')
    def test_legacy(self,aholab):
        for env in ({'IXI_BASQUE_ENGINE':'aholab'},{'IXI_AHOTTS_VOICE':'antton'}):
            with patch.dict(os.environ,env,clear=True):standard_synth('eu')
        self.assertEqual(aholab.call_count,2)
    @patch('engine.narration.piper_synth')
    def test_piper_override(self,piper):
        with patch.dict(os.environ,{'IXI_BASQUE_PIPER_MODEL':'/tmp/eu.onnx'},clear=True):
            standard_synth('eu')
        piper.assert_called_once_with('/tmp/eu.onnx')

if __name__=='__main__':unittest.main()
