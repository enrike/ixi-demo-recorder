"""Optional local HiTZ StyleTTS2 engine, isolated from recorder dependencies."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

DEFAULT_ROOT = Path.home()/'.local/share/ixi-demo-recorder/styletts2'
MODEL_DIR = Path('Models/Basque_Multispeaker_Phoneme_wavlm_normal')
FILES = {
    # The published file has a shorter name than the upstream model card.
    'config_basque_multispeaker_phoneme_wavlm.yml': MODEL_DIR/'config_basque_multispeaker_phoneme_wavlm_800_2nd_normal.yml',
    'epoch_2nd_00030.pth': MODEL_DIR/'epoch_2nd_00030.pth',
    'epoch_00200.pth': Path('Utils/ASR_basque/epoch_00200.pth'),
    'step_4000000.t7': Path('Utils/PLBERT_phoneme/step_4000000.t7'),
    'sample_maider.wav': Path('Demo/ref_maider.wav'),
    'sample_antton.wav': Path('Demo/ref_antton.wav'),
}
JDC = Path('Utils/JDC/bst.t7')
WORKER = Path(__file__).with_name('styletts_worker.py').resolve()

def style_root():
    return Path(os.environ.get('IXI_STYLETTS_ROOT', str(DEFAULT_ROOT))).expanduser().resolve()

class StyleTTS:
    def __init__(self, root=None, speaker='maider'):
        if speaker not in ('maider', 'antton'):
            raise ValueError('IXI_STYLETTS_SPEAKER must be maider or antton.')
        self.root=Path(root or style_root()).expanduser().resolve()
        self.speaker=speaker
        self.code=self.root/'code'
        self.python=self.root/'.venv/bin/python'

    @property
    def cue_dir(self):
        return self.root/'cues'/self.speaker

    def cue_path(self,text):
        return self.cue_dir/(hashlib.sha256(text.encode('utf-8')).hexdigest()+'.wav')

    def check(self,allow_cached=False):
        if allow_cached and self.cue_dir.is_dir():return
        required=[self.python,self.code/'inference.py',self.code/JDC,
                  self.code/f'Demo/ref_{self.speaker}.wav',
                  self.code/'phonemizer/modulo1y2/modulo1y2',
                  self.code/'phonemizer/dict']
        required += [self.code/p for p in FILES.values()]
        missing=[str(p) for p in required if not p.exists()]
        if missing:
            raise ValueError('StyleTTS2 not installed completely; run ./setup-styletts.sh. Missing: '+', '.join(missing))

    def batch(self, items):
        items=list(items)
        if not items:return
        missing=[]
        for text,path in items:
            clip=self.cue_path(text)
            if clip.is_file():
                with wave.open(str(clip),'rb') as wav:
                    if wav.getnframes()==0:raise ValueError(f'Empty pre-generated voice clip: {clip}')
                shutil.copyfile(clip,path)
            else:missing.append((text,path))
        if not missing:return
        self.check()
        items=missing
        jobs=[[text,str(Path(path).resolve())] for text,path in items]
        env=dict(os.environ, CUDA_VISIBLE_DEVICES='', OMP_NUM_THREADS='4',
                 MKL_NUM_THREADS='4', PYTHONUNBUFFERED='1', HF_HOME=str(self.root/'hf-cache'))
        with tempfile.TemporaryDirectory(prefix='ixi-styletts-') as tmp:
            manifest=Path(tmp)/'jobs.json'
            manifest.write_text(json.dumps(jobs,ensure_ascii=False),encoding='utf-8')
            try:
                subprocess.run([str(self.python),str(WORKER),str(self.code),self.speaker,str(manifest)],
                               cwd=self.code,env=env,check=True)
            except subprocess.CalledProcessError as exc:
                raise ValueError('StyleTTS2 synthesis failed; see output above. Try ./styletts-demo.sh first.') from exc
        for _,path in jobs:
            with wave.open(path,'rb') as wav:
                if wav.getnframes()==0:raise ValueError('StyleTTS2 returned empty speech.')

    def __call__(self,text,path):
        self.batch([(text,path)])
