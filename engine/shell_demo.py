"""Record a separate native landscape WIRESAMPLER performance; optional public name."""
import argparse
from datetime import datetime
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import tempfile

from engine.captions import media_duration,write_captions
from engine.history_montage import end_card_png
from engine.instrument_storyboard import language_scores
from engine.instrument_tutorial import load_voice
from engine.narration import PreparedSpeech,standard_synth,narrate
from engine.tutorial import DEPS,encode_part
from engine.util import run
from prepare_publication import prepare,check_package

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'storyboards'/'shell-demo.md'
PREFIX='wiresampler-demo'
OUTRO=6
LISTEN=12
LANGS=('EN','ES','IS','EU')

def checked_name(name):
    if not name or len(name)>40 or not re.fullmatch(r'[\w -]+',name,re.UNICODE) or not name.strip():
        raise ValueError('Use a short instrument name containing letters, digits, spaces or hyphens.')
    return name.strip()

def read_script(name='WIRESAMPLER'):
    name=checked_name(name)
    raw=SCRIPT.read_text(encoding='utf-8')
    parts=re.findall(r'^## (\d\d:\d\d)–(\d\d:\d\d) \| ([^\n]+)\n(.*?)(?=\n## |\Z)',raw,re.M|re.S)
    seconds=lambda stamp:int(stamp[:2])*60+int(stamp[3:])
    steps=[]
    last=0
    for start,end,title,body in parts:
        a,b=seconds(start),seconds(end)
        if a!=last or b<=a:raise ValueError('Non-contiguous demo storyboard.')
        tracks={}
        for lang,text in re.findall(r'^- \*\*(EN|ES|IS|EU):\*\* (.+)$',body,re.M):
            scores=language_scores(text.replace('{APP_NAME}',''))
            # Some very short single sentences have only one language
            # marker; require a unique match and independently labelled rows.
            if lang in tracks or scores[lang]<1 or scores[lang]<=max(v for k,v in scores.items() if k!=lang):
                raise ValueError(f'{title}: invalid {lang} text')
            tracks[lang]=text.replace('{APP_NAME}',name)
        if tracks and set(tracks)!=set(LANGS):
            raise ValueError(f'{title}: incomplete language tracks')
        steps.append({'title':title,'seconds':b-a,'text':tuple(tracks[k] for k in LANGS) if tracks else None})
        last=b
    if len(steps)!=10 or any(not s['text'] for s in steps[:8]) or any(s['text'] for s in steps[8:]):
        raise ValueError('Expected eight narrated scenes and two music-only closing scenes.')
    return steps

def rows(name):
    return [s['text'] for s in read_script(name) if s['text']]

def load_capture(folder):
    diag=folder/'diagnostics';source=diag/'demo-source.mkv'
    m=json.loads((diag/'demo-cues.json').read_text())
    name=checked_name(m['name'])
    duration=media_duration(source)
    cues=m['scenes']
    if ((m['app'],m['source']) not in (('wiresampler','native-wiresampler-demo'),('shell','native-shell-demo'))
            or abs(duration-m['duration'])>.1 or not cues
            or [c[2] for c in cues]!=[r[0] for r in rows(name)]
            or abs(cues[0][0])>.01 or any(not 0<=a<b<=duration for a,b,_ in cues)
            or any(abs(a[1]-b[0])>.01 for a,b in zip(cues,cues[1:]))
            or cues[-1][1]>math.floor(duration*30)/30-2/30-OUTRO-LISTEN+.2):
        raise ValueError('Incomplete WIRESAMPLER demo capture or mismatched storyboard.')
    return source,cues,duration,name

def render(folder,name=None):
    folder=folder.resolve();diag=folder/'diagnostics'
    final=folder/(PREFIX+'-hybrid.mp4')
    if any(folder.glob('*-demo-hybrid.mp4')):raise ValueError('Demo already rendered; original left untouched.')
    source,original,duration,recorded_name=load_capture(folder)
    name=checked_name(name or ('WIRESAMPLER' if recorded_name.casefold()=='shell' else recorded_name))
    localized=rows(name)
    cues=[[a,b,row[0]] for (a,b,_),row in zip(original,localized)]
    translations={en:tuple(rest) for en,*rest in localized}
    with tempfile.TemporaryDirectory(prefix='shell-render-',dir=diag) as tmp:
        tmp=Path(tmp)
        if name==recorded_name:
            synth,credit=load_voice(diag,localized)
        else:
            # Only public branding changes; no new native capture. The
            # recorded window itself still shows its original application name.
            voice,credit=standard_synth('en')
            synth=PreparedSpeech(voice,tmp/'renamed-voice','en')
            synth.prepare_many(row[0] for row in localized)
        part=tmp/'demo.mkv'
        seconds=encode_part(source,part,duration,diag/'demo-loudness.json',
                            intro_title=name+" | ixi audio",outro_card=end_card_png(tmp))
        if cues[-1][1]>seconds-OUTRO:raise RuntimeError('Narration overlaps the end card.')
        clean=diag/'demo-clean.mp4'
        run('ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-stats','-y','-i',part,
            '-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','256k',
            '-movflags','+faststart',clean)
        write_captions(cues,tmp,PREFIX,translations)
        candidate=tmp/'candidate.mp4'
        events=narrate(clean,tmp/(PREFIX+'-en.srt'),candidate,synth,
                       duck_db=4,language='en',max_speed=1.0,preview=False)
        if [e['text'] for e in events]!=[r[0] for r in localized]:
            raise RuntimeError('Narration cue mismatch.')
        write_captions([[e['start'],e['end'],e['text']] for e in events],tmp,PREFIX,translations)
        title=name+' — live sampling, moving loops and resampling | ixi audio'
        description=(name+' is an experimental live sampler with eight independent looping buffers, '
                     'spatial sound transformations, editable recorded movements and output resampling. '
                     'A single guitar recording is transformed into an evolving composition.')
        (tmp/'YouTube.txt').write_text(title+'\n\n'+description+'\n\nhttps://www.ixi-audio.net/\n'+credit+'\n',encoding='utf-8')
        run('ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-ss',str(cues[3][0]+2),
            '-i',candidate,'-frames:v','1','-threads','1',tmp/'thumbnail-preview.jpg')
        validated=tmp/final.name;candidate.rename(validated)
        paths,_=check_package(tmp)
        for p in paths:
            if p!=validated:shutil.copy2(p,folder/p.name)
        validated.replace(final)
        (diag/'demo-narration.json').write_text(json.dumps(events,indent=2,ensure_ascii=False)+'\n')
    prepare('wiresampler',folder)
    print('Demo:',final,flush=True)
    return final

def main(args,binary_for):
    from apps.shell_demo import ShellDemo
    p=argparse.ArgumentParser(description=__doc__,prog='record-demo.sh wiresampler')
    p.add_argument('binary',nargs='?',help='Optional WIRESAMPLER standalone executable')
    p.add_argument('--name',help='Public name for opening title, captions, voice and metadata (default WIRESAMPLER)')
    p.add_argument('--output',type=Path)
    p.add_argument('--input-audio',type=Path)
    p.add_argument('--session',type=Path)
    p.add_argument('--input-start',type=float)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument('--self-test',action='store_true')
    modes.add_argument('--binary-status',action='store_true')
    modes.add_argument('--montage',type=Path)
    modes.add_argument('--resume',type=Path)
    modes.add_argument('--internal-take',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args(args)
    if a.name is not None:
        try:a.name=checked_name(a.name)
        except ValueError as exc:p.error(str(exc))
    if a.self_test:
        take=object.__new__(ShellDemo);take.public_name=a.name or 'WIRESAMPLER'
        assert len(take.scene_actions())==8
        print('WIRESAMPLER demo storyboard/action checks passed; native rehearsal still required.')
        return
    if a.montage:
        render(a.montage.expanduser(),a.name);return
    if a.binary_status:
        try:binary=binary_for('wiresampler',a.binary)
        except (ValueError,OSError) as exc:p.error(str(exc))
        if not binary.is_file() or not os.access(binary,os.X_OK):p.error('Executable not found: '+str(binary))
        print('wiresampler  OK       '+str(binary));return
    if a.resume:
        try:load_capture(a.resume.expanduser())
        except (ValueError,OSError,KeyError,sp.SubprocessError):pass
        else:render(a.resume.expanduser(),a.name);return
    if not a.input_audio or not a.session:p.error('Supply --input-audio WAV and --session JSON.')
    a.input_audio=a.input_audio.expanduser().resolve();a.session=a.session.expanduser().resolve()
    if not a.input_audio.is_file() or not a.session.is_file():p.error('Input audio or session file not found.')
    if a.input_start is not None and (not math.isfinite(a.input_start) or a.input_start<0):p.error('Invalid input start.')
    if a.internal_take:
        take=ShellDemo(Path(a.binary),a.output)
        take.input_audio=a.input_audio;take.session_path=a.session;take.input_start=a.input_start
        take.public_name=a.name or 'WIRESAMPLER'
        take.run();return
    folder=(a.resume or a.output or ROOT/'outputs'/'wiresampler'/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    if (folder/(PREFIX+'-hybrid.mp4')).exists():p.error('Demo already completed.')
    if folder.exists() and any(folder.iterdir()):
        if not a.resume:p.error('Choose an empty output folder or use --resume.')
        failed=folder.with_name(folder.name+'-failed-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        folder.rename(failed)
        print('Previous failed take retained:',failed,flush=True)
    for dep in DEPS:
        if not shutil.which(dep):p.error('Missing command: '+dep)
    binary=binary_for('wiresampler',a.binary)
    if not binary.is_file() or not os.access(binary,os.X_OK):p.error('Executable not found: '+str(binary))
    folder.mkdir(parents=True,exist_ok=True)
    cmd=['xvfb-run','-a','-s','-screen 0 1800x1080x24 -nolisten tcp','dbus-run-session','--',
         'env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,str(ROOT/'record_demo.py'),'wiresampler',str(binary),'--internal-take',
         '--output',str(folder),'--name',a.name or 'WIRESAMPLER','--input-audio',str(a.input_audio),'--session',str(a.session)]
    if a.input_start is not None:cmd+=['--input-start',str(a.input_start)]
    print('Recording WIRESAMPLER performance into',folder,flush=True)
    sp.run(cmd,check=True)
    render(folder,a.name)
