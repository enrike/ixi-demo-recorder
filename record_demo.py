#!/usr/bin/env python3
"""Local launcher for ixi audio's native demo profiles."""
from __future__ import annotations
import argparse, ast, importlib, inspect, json, os, shutil, subprocess, sys, tempfile, textwrap
from datetime import datetime
from pathlib import Path
from engine.captions import INTRO, LANGUAGES, write_captions, read_srt, write_fixed_english, hybrid_from_clean

from engine.audio import normalize_existing

ROOT=Path(__file__).resolve().parent
PROFILES={'lauki':('apps.lauki','LaukiRecorder'), 'slicer':('apps.slicer','SlicerRecorder'), 'spindrum':('apps.spindrum','SpinDrumRecorder'), 'stocksynth':('apps.stocksynth','StockSynthRecorder'), 'grainbox':('apps.grainbox','GrainBoxRecorder')}


def profile(name):
    module,class_name=PROFILES[name]
    mod=importlib.import_module(module)
    return mod,getattr(mod,class_name)


def test_one(name):
    mod,cls=profile(name)
    with tempfile.TemporaryDirectory(prefix='ixi-test-') as tmp:
        folder=Path(tmp);mod.self_test(folder)
        # Ensure every actual scene message has all three translations.
        tree=ast.parse(textwrap.dedent(inspect.getsource(cls.perform)))
        messages=[INTRO]
        for n in ast.walk(tree):
            if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='begin':
                arg=n.args[1]
                messages.append(arg.value if isinstance(arg,ast.Constant) else getattr(mod,arg.id))
        for msg in messages:
            assert len(cls.translations[msg])==3 and all(cls.translations[msg])
        cues=[[i*6,(i+1)*6,msg] for i,msg in enumerate(messages)]
        prefix=cls.app_name+'-demo'
        write_captions(cues,folder,prefix,cls.translations)
        base=read_srt(folder/(prefix+'-en.srt'));assert base==cues
        for lang in LANGUAGES:
            track=read_srt(folder/f'{prefix}-{lang}.srt')
            assert [x[:2] for x in track]==[x[:2] for x in cues]
        write_fixed_english(base,folder)
        assert 'VST3' in (folder/'fixed-en.ass').read_text(encoding='utf-8')
    print(f'{cls.app_name} {cls.version}: offline scene, samples, layout and four-caption tests passed.')


def binary_for(name, user_path):
    if user_path:return Path(user_path).expanduser().resolve()
    env=os.environ.get('IXI_'+name.upper()+'_BIN')
    if env:return Path(env).expanduser().resolve()
    cfg=ROOT/'config.local.json'
    if cfg.exists():
        path=json.loads(cfg.read_text()).get(name)
        if path:return Path(path).expanduser().resolve()
    return ROOT/'executables'/profile(name)[1].app_name


def record_all(output_root=None):
    """Run configured native executables one at a time in independent sessions."""
    results=[]
    for name in PROFILES:
        try:
            binary=binary_for(name,None)
        except (OSError,ValueError,TypeError) as err:
            print(f'[{name}] Configuration error: {err}',flush=True)
            results.append((name,'FAILED',str(err)));continue
        if not binary.is_file() or not os.access(binary,os.X_OK):
            print(f'[{name}] Skipped: executable not found or not executable: {binary}',flush=True)
            results.append((name,'SKIPPED',str(binary)));continue
        folder=(output_root or ROOT/'outputs')/name/datetime.now().strftime('%Y%m%d-%H%M%S')
        folder=folder.expanduser().resolve()
        print(f'\n=== Recording {name} ===',flush=True)
        cmd=[sys.executable,str(Path(__file__).resolve()),name,str(binary),'--output',str(folder)]
        try:
            code=subprocess.run(cmd).returncode
        except OSError as err:
            print(f'[{name}] Failed to launch: {err}',flush=True)
            results.append((name,'FAILED',str(err)));continue
        results.append((name,'OK' if code==0 else f'FAILED ({code})',str(folder)))
    print('\n=== Batch summary ===',flush=True)
    for name,status,detail in results:print(f'{name:12} {status:12} {detail}',flush=True)
    return 0 if any(status=='OK' for _,status,_ in results) and all(status in ('OK','SKIPPED') for _,status,_ in results) else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('app',nargs='?',choices=tuple(PROFILES)+('all',))
    p.add_argument('binary',nargs='?',help='Path to the released native standalone')
    p.add_argument('--output',type=Path)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--hybrid-from',type=Path,help='Convert an earlier clean demo; original audio and SRTs are preserved')
    p.add_argument('--normalize-video',type=Path,help='Normalize an existing finished MP4 without re-encoding its video')
    p.add_argument('--internal',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.self_test:
        for name in (PROFILES if a.app in (None,'all') else [a.app]):test_one(name)
        print('No native GUI or audio capture was included in these offline tests.');return
    if a.hybrid_from:hybrid_from_clean(a.hybrid_from);return
    if a.normalize_video:normalize_existing(a.normalize_video);return
    if a.app=='all':
        if a.binary or a.internal:p.error('For all, configure executable paths in config.local.json; do not supply a single binary.')
        sys.exit(record_all(a.output))
    if not a.app:p.error('Choose an application: '+', '.join(PROFILES)+', all')
    mod,cls=profile(a.app);bin=binary_for(a.app,a.binary)
    if not bin.is_file() or not os.access(bin,os.X_OK):
        p.error(f'Executable not found: {bin}. Supply the path to {cls.app_name} {cls.version} standalone or configure config.local.json.')
    folder=(a.output or ROOT/'outputs'/a.app/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    if a.internal:
        cls(bin,folder).run();return
    for cmd in ('xvfb-run','dbus-run-session','xauth','xdotool','xwininfo','xsetroot','xset','openbox','zenity','jackd','jack_lsp','jack_connect','ffmpeg','ffprobe','import'):
        if not shutil.which(cmd):p.error('Missing command: '+cmd+' (see README)')
    if folder.exists() and any(folder.iterdir()):
        p.error(f'Output directory is not empty: {folder}. Choose a new directory.')
    test_one(a.app)
    print(f'Capturing {cls.app_name} {cls.version} into {folder}',flush=True)
    # Start D-Bus after Xvfb has set DISPLAY; keep the real desktop untouched.
    cmd=['xvfb-run','-a','-s','-screen 0 1800x1040x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,str(Path(__file__).resolve()),a.app,str(bin),'--output',str(folder),'--internal']
    os.execvp(cmd[0],cmd)


if __name__=='__main__':main()

