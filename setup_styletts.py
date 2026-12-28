"""Install the optional upstream TTS code, dependencies and weights locally."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

from engine.styletts import style_root, StyleTTS, FILES, JDC

UPSTREAM='https://github.com/AArriandiaga/StyleTTS2_basque.git'
UPSTREAM_COMMIT='a1ac47f09ea2953dee2b3fe589427ddaaa604cf5'
JDC_URL='https://raw.githubusercontent.com/yl4579/StyleTTS2/main/Utils/JDC/bst.t7'
DOWNLOAD_SCRIPT="""
from huggingface_hub import hf_hub_download
from pathlib import Path
import json,os,shutil,sys
for name,dest in json.loads(sys.argv[1]).items():
    dest=Path(dest)
    if dest.exists() and dest.stat().st_size:continue
    dest.parent.mkdir(parents=True,exist_ok=True)
    print(f'Downloading {name}...',flush=True)
    src=Path(hf_hub_download(repo_id='HiTZ/StyleTTS2-eu',filename=name)).resolve()
    temp=dest.with_name(dest.name+'.part')
    temp.unlink(missing_ok=True)
    try:
        os.link(src,temp)  # Share cached weights, rather than duplicate gigabytes.
    except OSError:
        shutil.copyfile(src,temp)
    temp.replace(dest)
"""
def run(*args,**kwargs):
    subprocess.run([str(s) for s in args],check=True,**kwargs)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--python',default=sys.executable,help='Python interpreter for separate environment')
    args=p.parse_args()
    root=style_root();root.mkdir(parents=True,exist_ok=True)
    code=root/'code';venv=root/'.venv';python=venv/'bin/python'
    if not code.exists():
        run('git','clone','--no-checkout','--depth','1',UPSTREAM,code)
        run('git','-C',code,'fetch','--depth','1','origin',UPSTREAM_COMMIT)
        run('git','-C',code,'checkout','--detach',UPSTREAM_COMMIT)
    if not (code/'inference.py').is_file():raise ValueError(f'Unexpected code checkout: {code}')
    if not python.exists():run(args.python,'-m','venv',venv)
    env=dict(os.environ,HF_HOME=str(root/'hf-cache'))
    marker=root/'dependencies-installed'
    if not marker.exists():
        run(python,'-m','pip','install','--upgrade','pip','setuptools','wheel')
        run(python,'-m','pip','install','torch','torchaudio','--index-url','https://download.pytorch.org/whl/cpu')
        run(python,'-m','pip','install','-r',code/'requirements.txt','huggingface_hub','transformers<5')
        marker.touch()
    import json
    run(python,'-c',DOWNLOAD_SCRIPT,json.dumps({name:str(code/dest) for name,dest in FILES.items()}),env=env)
    jdc=code/JDC
    if not jdc.exists() or not jdc.stat().st_size:
        jdc.parent.mkdir(parents=True,exist_ok=True)
        temp=jdc.with_suffix('.part')
        urllib.request.urlretrieve(JDC_URL,temp)
        temp.replace(jdc)
    phon=code/'phonemizer/modulo1y2/modulo1y2'
    if phon.is_file():phon.chmod(phon.stat().st_mode|0o100)
    for speaker in ('maider','antton'):StyleTTS(root,speaker).check()
    print('StyleTTS2 installed. Now try ./styletts-demo.sh maider (or antton).')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:sys.exit(f'StyleTTS2 setup stopped: {exc}')
