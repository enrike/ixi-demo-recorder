"""Install the optional local voice resources outside this project."""
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
from engine.narration import DEFAULT_MODEL, DEFAULT_AHOTTS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    group=p.add_mutually_exclusive_group()
    group.add_argument('--english-only',action='store_true')
    group.add_argument('--basque-only',action='store_true')
    p.add_argument('--basque-voice',choices=('maider','antton'),default='maider')
    a=p.parse_args()
    if not a.basque_only:
        if not DEFAULT_MODEL.is_file() or not DEFAULT_MODEL.with_suffix('.onnx.json').is_file():
            DEFAULT_MODEL.parent.mkdir(parents=True,exist_ok=True)
            module='piper_tts' if importlib.util.find_spec('piper_tts') else 'piper'
            subprocess.run([sys.executable,'-m',module+'.download_voices','--data-dir',str(DEFAULT_MODEL.parent),DEFAULT_MODEL.stem],check=True)
        print('English voice:',DEFAULT_MODEL)
    if not a.english_only:
        from huggingface_hub import hf_hub_download
        root=Path(os.environ.get('IXI_AHOTTS_DIR',str(DEFAULT_AHOTTS))).expanduser().resolve()
        root.parent.mkdir(parents=True,exist_ok=True)
        if not root.exists():
            subprocess.run(['git','clone','https://github.com/hitz-zentroa/aHoTTS.git',str(root)],check=True)
        binary=root/'ahotts/tts'
        if not binary.is_file():p.error('Aholab repository does not contain its Linux executable: '+str(root))
        folder=root/'ahotts/voices/eu'/a.basque_voice;folder.mkdir(parents=True,exist_ok=True)
        if not (folder/'vits.onnx').is_file():
            cached=hf_hub_download(repo_id='HiTZ/TTS-eu_'+a.basque_voice,filename='vits.onnx')
            shutil.copyfile(cached,folder/'vits.onnx')
        print('Basque voice:',folder)
if __name__=='__main__':main()
