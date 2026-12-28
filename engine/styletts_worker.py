"""Runs only inside the optional StyleTTS2 Python environment."""
import json
import os
from pathlib import Path
import sys

def main():
    code,speaker,manifest=sys.argv[1:]
    code=Path(code).resolve()
    sys.path.insert(0,str(code))
    os.chdir(code)
    import torch
    import soundfile as sf
    import numpy as np
    # Upstream reads a WAV reference through torchaudio.load. SoundFile
    # handles these WAVs directly and avoids a separate TorchCodec runtime.
    import inference
    def load_reference(path):
        wav,sr=sf.read(path,dtype='float32',always_2d=True)
        return torch.from_numpy(wav.T.copy()),sr
    inference.torchaudio.load=load_reference
    torch.set_num_threads(4)
    torch.manual_seed(0)
    model_dir=code/'Models/Basque_Multispeaker_Phoneme_wavlm_normal'
    synth=inference.Synthesizer(
        config=str(model_dir/'config_basque_multispeaker_phoneme_wavlm_800_2nd_normal.yml'),
        checkpoint=str(model_dir/'epoch_2nd_00030.pth'),
        ref=str(code/f'Demo/ref_{speaker}.wav'),device='cpu')
    if getattr(synth,'_phon',None) is None:
        raise RuntimeError('Basque phonemizer failed to initialize.')
    jobs=json.loads(Path(manifest).read_text(encoding='utf-8'))
    for i,(text,path) in enumerate(jobs,1):
        print(f'StyleTTS2 {speaker}: {i}/{len(jobs)}',flush=True)
        # The phonemizer uses ISO-8859-15; say the web address rather
        # than feeding punctuation that is not intended to be spoken.
        spoken=text.replace('—', ',').replace('–', ',')
        if spoken=='enrike.ixi-audio.net/Txalaparta':
            spoken='enrike puntu ixi audio puntu net, Txalaparta.'
        wav=synth.run(spoken)
        if not np.isfinite(wav).all() or not np.size(wav):
            raise RuntimeError('Invalid generated speech.')
        sf.write(path,wav,24000,subtype='PCM_16')

if __name__=='__main__':main()
