"""Record and render a separate native instrument tutorial, starting with Clinamen."""
from __future__ import annotations

import argparse
from datetime import datetime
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
APP='clinamen'
PROFILE='clinamen-tutorial'
PREFIX=PROFILE+'-demo'
TITLE='Clinamen — instrument tutorial: encounters and resonances'
OUTRO=6

def load_capture(folder):
    diag=folder/'diagnostics'
    source=diag/'tutorial-source.mkv'
    manifest=json.loads((diag/'tutorial-cues.json').read_text())
    marks=json.loads((diag/'tutorial-marks.json').read_text())
    chapters=load_storyboard(APP)
    rows=all_rows(chapters)
    duration=media_duration(source)
    cues=manifest['scenes']
    if (manifest['app']!=PROFILE or manifest['source']!='native-instrument-tutorial'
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

def render(folder):
    folder=folder.resolve()
    diag=folder/'diagnostics'
    final=folder/(PREFIX+'-hybrid.mp4')
    if final.exists():raise ValueError('Tutorial already rendered.')
    source,cues,marks,duration,chapters=load_capture(folder)
    rows=all_rows(chapters)
    translations={en:tuple(rest) for en,*rest in rows}
    synth,credit=load_voice(diag,rows)
    with tempfile.TemporaryDirectory(prefix='instrument-render-',dir=diag) as tmp:
        tmp=Path(tmp)
        part=tmp/'tutorial.mkv'
        seconds=encode_part(source,part,duration,diag/'tutorial-loudness.json',marks=marks,
                            intro_title='Clinamen - instrument tutorial',outro_card=end_card_png(tmp))
        if cues[-1][1]>seconds-OUTRO+.001:
            raise RuntimeError('Narration overlaps the end card.')
        clean=diag/'tutorial-clean.mp4'
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-i',part,
            '-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','256k',
            '-movflags','+faststart',clean)
        write_captions(cues,tmp,PREFIX,translations)
        candidate=tmp/'candidate.mp4'
        events=narrate(clean,tmp/(PREFIX+'-en.srt'),candidate,synth,
                       language='en',max_speed=1.0,preview=False)
        if [e['text'] for e in events]!=[r[0] for r in rows]:
            raise RuntimeError('Narration cue mismatch.')
        speech=[[event['start'],event['end'],cue[2]] for event,cue in zip(events,cues)]
        write_captions(speech,tmp,PREFIX,translations)
        stamps=[];i=0
        for title,chapter in chapters:
            stamps.append(chapter_stamp(cues[i][0])+' '+title)
            i+=len(chapter)
        (tmp/'YouTube.txt').write_text(TITLE+'\n\nLearn how Clinamen works: encounters, trajectories, sound sources, rhythmic synthesis and the resonating plate. See the ixi audio general tutorial for the common features of the instruments.\n\n'
            +'\n'.join(stamps)+'\n'+chapter_stamp(seconds-OUTRO)+' ixi audio\n\nhttps://www.ixi-audio.net/\n'+credit+'\n',encoding='utf-8')
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss','10','-i',candidate,
            '-frames:v','1','-threads','1',tmp/'thumbnail-preview.jpg')
        validated=tmp/final.name;candidate.rename(validated)
        paths,_=check_package(tmp)
        for path in paths:
            if path!=validated:shutil.copy2(path,folder/path.name)
        validated.replace(final)
        (diag/'narration.json').write_text(json.dumps(events,indent=2,ensure_ascii=False)+'\n')
    prepare(PROFILE,folder)
    print('Tutorial:',final,flush=True)
    return final

def main(args,binary_for):
    p=argparse.ArgumentParser(description=__doc__,prog='record-demo.sh clinamen-tutorial')
    p.add_argument('binary',nargs='?',help='Optional native Clinamen standalone path')
    p.add_argument('--output',type=Path)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--self-test',action='store_true')
    modes.add_argument('--montage',type=Path,help='Render without recording again')
    modes.add_argument('--resume',type=Path,help='Reuse complete capture or retry interrupted recording')
    modes.add_argument('--internal-take',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args(args)
    if a.self_test:
        from apps.tutorial_clinamen import ClinamenTutorial
        assert len(object.__new__(ClinamenTutorial).scene_actions())==len(all_rows(load_storyboard(APP)))
        print('Clinamen storyboard/action checks passed; native rehearsal still required.')
        return
    if a.internal_take:
        from apps.tutorial_clinamen import ClinamenTutorial
        ClinamenTutorial(Path(a.binary),a.output).run()
        return
    if a.montage:
        render(a.montage.expanduser())
        return
    folder=(a.resume or a.output or ROOT/'outputs'/PROFILE/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    if (folder/(PREFIX+'-hybrid.mp4')).exists():p.error('Tutorial already completed.')
    if a.resume:
        try:load_capture(folder)
        except (ValueError,OSError,KeyError,sp.SubprocessError):pass
        else:
            render(folder);return
    if folder.exists() and any(folder.iterdir()):
        if not a.resume:p.error('Choose an empty output folder or use --resume.')
        failed=folder.with_name(folder.name+'-failed-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        folder.rename(failed)
        print('Previous failed take retained:',failed,flush=True)
    for dep in DEPS:
        if not shutil.which(dep):p.error('Missing command: '+dep+' (see README)')
    binary=binary_for(APP,a.binary)
    if not binary.is_file() or not os.access(binary,os.X_OK):p.error('Executable not found: '+str(binary))
    folder.mkdir(parents=True,exist_ok=True)
    cmd=['xvfb-run','-a','-s','-screen 0 1800x1080x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,str(ROOT/'record_demo.py'),PROFILE,str(binary),'--internal-take','--output',str(folder)]
    print('Recording Clinamen tutorial into',folder,flush=True)
    sp.run(cmd,check=True)
    render(folder)
