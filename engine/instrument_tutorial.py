"""Record and render a separate native instrument tutorial, for the native instruments."""
from __future__ import annotations

import argparse
from datetime import datetime
import importlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from engine.captions import write_captions,media_duration
from engine.history_montage import end_card_png
from engine.instrument_storyboard import load_storyboard,all_rows
from engine.narration import narrate,speech_text
from engine.tutorial import DEPS,encode_part,chapter_stamp
from engine.util import run
from prepare_publication import prepare,check_package

ROOT=Path(__file__).resolve().parents[1]
INSTRUMENTS={
    'lauki': ('Lauki','LaukiTutorial','independent loops, Gate, Gap, spatial pitch and resampling'),
    'slicer': ('Slicer','SlicerTutorial','sample slicing, control nodes, layers and resampling'),
    'spindrum': ('SpinDrum','SpinDrumTutorial','independent rotations, polyrhythm, phase and resampling'),
    'stocksynth': ('StockSynth','StockSynthTutorial','sample-based synthesis, movement, pitch and modulation'),
    'grainbox': ('GrainBox','GrainBoxTutorial','granular synthesis, spatial controls, movement and resampling'),
    'wiresampler': ('WIRESAMPLER','ShellTutorial','eight looping buffers, spatial mixing, delayed points, movement and sequential resampling'),
    'clinamen': ('Clinamen','ClinamenTutorial','encounters, trajectories, sound sources, rhythmic synthesis and the resonating plate'),
}

def tutorial_class(app):
    return getattr(importlib.import_module('apps.tutorial_'+('shell' if app=='wiresampler' else app)),INSTRUMENTS[app][1])

OUTRO=6

def load_capture(folder,app='clinamen'):
    profile=app+'-tutorial'
    diag=folder/'diagnostics'
    source=diag/'tutorial-source.mkv'
    manifest=json.loads((diag/'tutorial-cues.json').read_text())
    marks=json.loads((diag/'tutorial-marks.json').read_text())
    chapters=load_storyboard(app)
    rows=all_rows(chapters)
    duration=media_duration(source)
    cues=manifest['scenes']
    if (manifest['app']!=profile or manifest['source']!='native-instrument-tutorial'
            or abs(duration-manifest['duration'])>.1
            or [c[2] for c in cues]!=[r[0] for r in rows] or not cues
            or abs(cues[0][0])>.01 or any(not 0<=a<b<=duration for a,b,_ in cues)
            or any(abs(a[1]-b[0])>.01 for a,b in zip(cues,cues[1:]))
            or cues[-1][1]>math.floor(duration*30)/30-2/30-OUTRO):
        raise ValueError('Incomplete tutorial capture, mismatched text or missing outro.')
    return source,cues,marks,duration,chapters

def load_voice(diag,rows):
    """Reuse the exact English PCM measured before capture (Piper can vary)."""
    manifest=json.loads((diag/'prepared-voice.json').read_text())
    if manifest['language']!='en' or [row['text'] for row in manifest['rows']]!=[r[0] for r in rows]:
        raise ValueError('Prepared English voice does not match storyboard.')
    clips={}
    for row in manifest['rows']:
        clip=row['clip']
        if not clip.isascii() or not clip.endswith('.wav') or Path(clip).name!=clip:
            raise ValueError('Invalid prepared voice file name.')
        path=diag/'prepared-voice'/clip
        if not path.is_file():raise ValueError('Missing prepared voice: '+clip)
        clips[speech_text(row['text'],'en')]=path
    def synth(spoken,path):
        shutil.copyfile(clips[spoken],path)
    return synth,manifest['credit']

def render(folder,app='clinamen'):
    name,_,description=INSTRUMENTS[app]
    profile=app+'-tutorial'
    prefix=profile+'-demo'
    folder=folder.resolve()
    diag=folder/'diagnostics'
    final=folder/(prefix+'-hybrid.mp4')
    if final.exists():raise ValueError('Tutorial already rendered.')
    source,cues,marks,duration,chapters=load_capture(folder,app)
    rows=all_rows(chapters)
    translations={en:tuple(rest) for en,*rest in rows}
    synth,credit=load_voice(diag,rows)
    with tempfile.TemporaryDirectory(prefix='instrument-render-',dir=diag) as tmp:
        tmp=Path(tmp)
        part=tmp/'tutorial.mkv'
        seconds=encode_part(source,part,duration,diag/'tutorial-loudness.json',marks=marks,
                            intro_title=name+' - instrument tutorial',outro_card=end_card_png(tmp))
        if cues[-1][1]>seconds-OUTRO+.001:
            raise RuntimeError('Narration overlaps the end card.')
        clean=diag/'tutorial-clean.mp4'
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-i',part,
            '-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','256k',
            '-movflags','+faststart',clean)
        write_captions(cues,tmp,prefix,translations)
        candidate=tmp/'candidate.mp4'
        events=narrate(clean,tmp/(prefix+'-en.srt'),candidate,synth,
                       language='en',max_speed=1.0,preview=False)
        if [e['text'] for e in events]!=[r[0] for r in rows]:
            raise RuntimeError('Narration cue mismatch.')
        speech=[[event['start'],event['end'],cue[2]] for event,cue in zip(events,cues)]
        write_captions(speech,tmp,prefix,translations)
        stamps=[];i=0
        for title,chapter in chapters:
            stamps.append(chapter_stamp(cues[i][0])+' '+title)
            i+=len(chapter)
        (tmp/'YouTube.txt').write_text(name+' — instrument tutorial\n\nLearn how '+name+' works: '+description+'. See the ixi audio general tutorial for the common features of the instruments.\n\n'
            +'\n'.join(stamps)+'\n'+chapter_stamp(seconds-OUTRO)+' ixi audio\n\nhttps://www.ixi-audio.net/\n'+credit+'\n',encoding='utf-8')
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss','10','-i',candidate,
            '-frames:v','1','-threads','1',tmp/'thumbnail-preview.jpg')
        validated=tmp/final.name;candidate.rename(validated)
        paths,_=check_package(tmp)
        for path in paths:
            if path!=validated:shutil.copy2(path,folder/path.name)
        validated.replace(final)
        (diag/'narration.json').write_text(json.dumps(events,indent=2,ensure_ascii=False)+'\n')
    prepare(profile,folder)
    print('Tutorial:',final,flush=True)
    return final

def main(args,binary_for,app='clinamen'):
    name=INSTRUMENTS[app][0]
    profile=app+'-tutorial'
    prefix=profile+'-demo'
    p=argparse.ArgumentParser(description=__doc__,prog='record-demo.sh '+profile)
    p.add_argument('binary',nargs='?',help='Optional native '+name+' standalone path')
    p.add_argument('--output',type=Path)
    if app=='wiresampler':
        p.add_argument('--input-audio',type=Path,help='Local audio recording fed to WIRESAMPLER via JACK')
        p.add_argument('--session',type=Path,help='Saved WIRESAMPLER or legacy SHELL JSON session (its buffers are filled live)')
        p.add_argument('--input-start',type=float,help='Starting offset in seconds; default: select an active passage')
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--self-test',action='store_true')
    modes.add_argument('--binary-status',action='store_true',help='Resolve the native standalone without recording')
    modes.add_argument('--montage',type=Path,help='Render without recording again')
    modes.add_argument('--resume',type=Path,help='Reuse complete capture or retry interrupted recording')
    modes.add_argument('--internal-take',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args(args)
    if a.self_test:
        cls=tutorial_class(app)
        assert len(object.__new__(cls).scene_actions())==len(all_rows(load_storyboard(app)))
        print(name+' storyboard/action checks passed; native rehearsal still required.')
        return
    if a.binary_status:
        try:binary=binary_for(app,a.binary)
        except (ValueError,OSError) as exc:p.error(str(exc))
        if not binary.is_file() or not os.access(binary,os.X_OK):p.error('Executable not found: '+str(binary))
        print(f'{app:12} OK       {binary}')
        return
    if a.internal_take:
        take=tutorial_class(app)(Path(a.binary),a.output)
        if app=='wiresampler':
            take.input_audio=a.input_audio;take.session_path=a.session;take.input_start=a.input_start
        take.run()
        return
    if a.montage:
        render(a.montage.expanduser(),app)
        return
    folder=(a.resume or a.output or ROOT/'outputs'/profile/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    if (folder/(prefix+'-hybrid.mp4')).exists():p.error('Tutorial already completed.')
    if a.resume:
        try:load_capture(folder,app)
        except (ValueError,OSError,KeyError,sp.SubprocessError):pass
        else:
            render(folder,app);return
    if app=='wiresampler':
        if not a.input_audio or not a.session:
            p.error('WIRESAMPLER requires --input-audio WAV and --session JSON (keep the original files locally).')
        a.input_audio=a.input_audio.expanduser().resolve();a.session=a.session.expanduser().resolve()
        if not a.input_audio.is_file() or not a.session.is_file():p.error('Input audio or session file not found.')
        if a.input_start is not None and (not math.isfinite(a.input_start) or a.input_start<0):p.error('Invalid input start.')
    if folder.exists() and any(folder.iterdir()):
        if not a.resume:p.error('Choose an empty output folder or use --resume.')
        failed=folder.with_name(folder.name+'-failed-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        folder.rename(failed)
        print('Previous failed take retained:',failed,flush=True)
    for dep in DEPS:
        if not shutil.which(dep):p.error('Missing command: '+dep+' (see README)')
    binary=binary_for(app,a.binary)
    if not binary.is_file() or not os.access(binary,os.X_OK):p.error('Executable not found: '+str(binary))
    folder.mkdir(parents=True,exist_ok=True)
    cmd=['xvfb-run','-a','-s','-screen 0 1800x1080x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,str(ROOT/'record_demo.py'),profile,str(binary),'--internal-take','--output',str(folder)]
    if app=='wiresampler':
        cmd+=['--input-audio',str(a.input_audio),'--session',str(a.session)]
        if a.input_start is not None:cmd+=['--input-start',str(a.input_start)]
    print('Recording '+name+' tutorial into',folder,flush=True)
    sp.run(cmd,check=True)
    render(folder,app)
