"""Capture separate native tutorial takes; assemble and narrate without re-recording."""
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

from apps.tutorial_text import ORDER, SCENES, TRANSLATIONS
from apps.tutorial_previous import PREVIOUS_EN, PREVIOUS_COMMON_EN
from engine.audio import normalization_plan, write_report
from engine.captions import LANDSCAPE_FILTER, media_duration, write_captions
from engine.history_montage import end_card_png
from engine.narration import standard_synth, narrate
from engine.util import run, output
from engine.tutorial_marks import write_marks_ass
from engine.tutorial_audio import validate_common_audio
from prepare_publication import prepare, check_package

ROOT=Path(__file__).resolve().parents[1]
PREFIX='ixi-tutorial-demo'
BASE_TAKES=('lauki','clinamen')
FPS=30
OUTRO=6
TITLE='ixi audio instruments — General tutorial: common features'
DEPS=('xvfb-run','dbus-run-session','xauth','xdotool','xwininfo','xsetroot',
      'xset','openbox','zenity','jackd','jack_lsp','jack_connect',
      'ffmpeg','ffprobe','import','convert')


def take_paths(folder,app):
    diag=folder/app/'diagnostics'
    return diag/'tutorial-source.mkv',diag/'tutorial-cues.json'


def load_take(folder,app):
    source,manifest=take_paths(folder,app)
    m=json.loads(manifest.read_text())
    if m['app']!=app or m['source']!='native-tutorial' or not source.is_file():
        raise ValueError(f'No completed native tutorial take for {app}.')
    duration=media_duration(source)
    if abs(duration-m['duration'])>.1:
        raise ValueError(f'Mismatched capture duration for {app}.')
    return source,validate_cues(app,m['scenes'],duration),duration


def validate_cues(app,cues,duration):
    expected=[[SCENES[k][2] for k in ORDER[app]]]
    if all(k in PREVIOUS_EN for k in ORDER[app]):
        expected.append([PREVIOUS_EN[k] for k in ORDER[app]])
    if app=='lauki-common':
        expected.append([PREVIOUS_COMMON_EN.get(k,SCENES[k][2]) for k in ORDER[app]])
    if ([c[2] for c in cues] not in expected
        or abs(cues[0][0])>.01 or
        any(not 0<=a<b<=duration+.001 for a,b,_ in cues) or
        any(abs(a[1]-b[0])>.01 for a,b in zip(cues,cues[1:])) or abs(cues[-1][1]-duration)>.01):
        raise ValueError(f'Incomplete or mistimed tutorial take for {app}.')
    return [[a,b,SCENES[key][2]] for key,(a,b,_) in zip(ORDER[app],cues)]


def recover_common(folder):
    """Promote a complete take rejected only by the old musical outro test.

    The partial recording and diagnostics stay untouched. Do not recover
    interrupted actions, incomplete cue timelines, or silent demonstrations.
    """
    app='lauki-common'
    source,manifest=take_paths(folder,app)
    diagnostic=source.parent
    if source.exists() or manifest.exists():return False
    partial=diagnostic/'partial-capture.mkv'
    cues_path=diagnostic/'partial-cues.json'
    error=diagnostic/'error.txt'
    if not all(p.is_file() for p in (partial,cues_path,error)):return False
    if 'RuntimeError: Native audio silence: inspect raw-outro-volume.txt before normalizing.' not in error.read_text():
        return False
    duration=media_duration(partial)
    cues=validate_cues(app,json.loads(cues_path.read_text()),duration)
    validate_common_audio(partial,cues,diagnostic)
    try:os.link(partial,source)
    except OSError:shutil.copy2(partial,source)
    manifest.write_text(json.dumps({'app':app,'source':'native-tutorial','duration':duration,
                                    'scenes':cues,'recovered_from':partial.name},indent=2,ensure_ascii=False)+'\n')
    print('Recovered completed common-features take; no application re-recording.',flush=True)
    if not (diagnostic/'tutorial-marks.json').is_file():
        print('The original pointer is retained, but annotation events were not saved by the old failed take.',flush=True)
    return True


def encode_part(source,target,limit,report_path,marks=None,intro_title=False,outro_card=None,outro_seconds=6):
    """Integer-frame boundaries; PCM intermediate prevents AAC priming at cuts."""
    # Reserve two frames for timestamp rounding; never freeze a missing tail.
    frames=math.floor(limit*FPS)-2
    if frames<=0:raise ValueError('Tutorial footage too short.')
    seconds=frames/FPS
    fade=2.0 if outro_card else .18
    fades=f'afade=t=in:st=0:d=0.12,afade=t=out:st={max(0,seconds-fade):.6f}:d={fade}'
    print('Analyzing source audio...',flush=True)
    audio,report=normalization_plan(source,fades)
    vf='setpts=PTS-STARTPTS'
    if marks is not None:
        source_meta=json.loads(output('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',source))
        stream=source_meta['streams'][0]
        if marks['size']!=[stream['width'],stream['height']]:
            raise ValueError('Tutorial annotation geometry does not match the capture.')
        ass=target.parent/(target.stem+'-marks.ass')
        write_marks_ass(ass,marks,seconds)
        # Use a simple relative path, eliminating ffmpeg escaping issues for
        # output directories with spaces and punctuation.
        vf+=",ass="+ass.name
    vf+=','+LANDSCAPE_FILTER+',fps=30'
    if isinstance(intro_title,str):
        vf+=",drawtext=font='DejaVu Sans':text='"+intro_title+"':fontsize=44:fontcolor=white:box=1:boxcolor=black@0.72:boxborderw=12:x=(w-tw)/2:y=70:enable='lt(t,5)'"
    elif intro_title:
        vf+=",drawtext=font='DejaVu Sans':text='ixi audio - General tutorial':fontsize=44:fontcolor=white:box=1:boxcolor=black@0.72:boxborderw=12:x=(w-tw)/2:y=70:enable='lt(t,5)'"
        vf+=",drawtext=font='DejaVu Sans':text='Common features of the native ixi instruments':fontsize=30:fontcolor=white:box=1:boxcolor=black@0.72:boxborderw=9:x=(w-tw)/2:y=134:enable='lt(t,5)'"

    # Encode the finite video first; do not make a video frame limit
    # compete with an unbounded audio padding filter in the same scheduler.
    # Load the static PNG inside the filtergraph, rather than as another
    # independent demuxer. Native capture and original sound are unchanged.
    with tempfile.TemporaryDirectory(prefix='video-part-',dir=target.parent.resolve()) as tmp:
        tmp=Path(tmp)
        video=tmp/'picture.mkv'
        picture=['-map','0:v:0','-vf',vf]
        if outro_card:
            if seconds<=outro_seconds:raise ValueError('Tutorial footage too short for end card.')
            card=tmp/'end.png'
            shutil.copyfile(outro_card,card)
            card_relative=card.relative_to(target.parent.resolve()).as_posix()
            picture=['-filter_complex_threads','1','-filter_complex',
                     f"[0:v]{vf}[app];movie={card_relative}[end];[app][end]overlay=enable='gte(t,{seconds-outro_seconds:.9f})'[picture]",
                     '-map','[picture]']
        print(f'Encoding tutorial picture ({seconds:.1f} seconds)...',flush=True)
        run('ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-stats','-stats_period','2',
            '-y','-i',source.resolve(),*picture,'-an','-sn','-dn',
            '-frames:v',frames,'-c:v','libx264','-preset','veryfast','-crf','19',
            '-pix_fmt','yuv420p',video.resolve(),cwd=target.parent)
        print('Adding normalized stereo audio...',flush=True)
        run('ffmpeg','-nostdin','-hide_banner','-loglevel','warning','-stats','-stats_period','2',
            '-y','-i',video.resolve(),'-i',source.resolve(),
            '-map','0:v:0','-map','1:a:0','-c:v','copy',
            '-af','aresample=48000:async=1:first_pts=0,'+audio+
                  f',apad=whole_dur={seconds:.9f},atrim=duration={seconds:.9f}',
            '-t',f'{seconds:.9f}','-c:a','pcm_s16le','-ar','48000','-ac','2',target.resolve())
    print('Checking rendered frames and stereo sound...',flush=True)
    meta=json.loads(output('ffprobe','-v','error','-count_frames','-show_streams','-of','json',target))
    v=next(s for s in meta['streams'] if s['codec_type']=='video')
    a=next(s for s in meta['streams'] if s['codec_type']=='audio')
    if int(v['nb_read_frames'])!=frames or a['channels']!=2:
        raise RuntimeError('Tutorial segment has missing frames or stereo audio.')
    write_report(report_path,report)
    return seconds


def offset_cues(cues,offset,seconds):
    """Map all measured scene bounds to the exact encoded timeline."""
    result=[]
    for a,b,text in cues:
        end=min(b,seconds)
        if end-a<1:raise ValueError('A tutorial chapter disappeared at a cut.')
        result.append([offset+a,offset+end,text])
    return result


def chapter_stamp(seconds):
    m,s=divmod(int(seconds),60)
    return f'{m}:{s:02d}'


def render(folder):
    folder=folder.resolve()
    diag=folder/'diagnostics';diag.mkdir(exist_ok=True)
    final=folder/(PREFIX+'-hybrid.mp4')
    if final.exists():raise ValueError('Tutorial already rendered; choose a different output folder.')
    takes=[load_take(folder,app) for app in ORDER]
    with tempfile.TemporaryDirectory(prefix='tutorial-render-',dir=diag) as tmp:
        tmp=Path(tmp);parts=[];cues=[];offset=0
        for app,(source,local,duration) in zip(ORDER,takes):
            part=tmp/(app+'.mkv')
            mark_file=source.parent/'tutorial-marks.json'
            marks=json.loads(mark_file.read_text()) if mark_file.is_file() else None
            if marks is None:print(f'Note: {app} is an older take with no cursor/focus log.',flush=True)
            seconds=encode_part(source,part,duration,diag/(app+'-loudness.json'),marks=marks,intro_title=app=='lauki')
            cues.extend(offset_cues(local,offset,seconds))
            parts.append((part,seconds));offset+=seconds
        card=end_card_png(tmp)
        part=tmp/'end.mkv'
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','30','-i',card,
            '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t',OUTRO,
            '-frames:v',OUTRO*FPS,'-c:v','libx264','-preset','veryfast','-crf','19',
            '-pix_fmt','yuv420p','-c:a','pcm_s16le',part)
        parts.append((part,OUTRO))
        concat=tmp/'pieces.txt'
        concat.write_text(''.join(f"file '{p.name}'\nduration {d:.9f}\n" for p,d in parts))
        clean=diag/'tutorial-clean.mp4'
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-f','concat','-safe','0','-i',concat,
            '-map','0:v:0','-map','0:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',clean)
        if abs(media_duration(clean)-offset-OUTRO)>.2:
            raise RuntimeError('Tutorial montage duration mismatch.')
        # Write measured scene cues for synthesis, then replace each caption's
        # interval with the real speech interval for all four languages.
        write_captions(cues,tmp,PREFIX,TRANSLATIONS)
        synth,credit=standard_synth('en')
        candidate=tmp/'candidate.mp4'
        events=narrate(clean,tmp/(PREFIX+'-en.srt'),candidate,synth,
                       language='en',preview=False)
        if len(events)!=len(cues):raise RuntimeError('Missing tutorial narration.')
        speech=[[event['start'],event['end'],cue[2]] for event,cue in zip(events,cues)]
        write_captions(speech,folder,PREFIX,TRANSLATIONS)
        (diag/'narration.json').write_text(json.dumps(events,indent=2,ensure_ascii=False)+'\n')
        (diag/'chapter-cues.json').write_text(json.dumps(cues,indent=2,ensure_ascii=False)+'\n')
        chapters='\n'.join(f"{chapter_stamp(cue[0])} {SCENES[key][0]}"
                           for key,cue in zip(sum((list(v) for v in ORDER.values()),[]),cues))
        (folder/'YouTube.txt').write_text(
            TITLE+'\n\nLearn the common interface and workflows across the native ixi instruments. Lauki and Clinamen are used as examples; individual tutorials cover instrument-specific features. '
            'The instruments generate all the sound; no background music.\n\n'+chapters+
            f'\n{chapter_stamp(offset)} ixi audio\n\nhttps://www.ixi-audio.net/\n'+credit+'\n',encoding='utf-8')
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss','10','-i',candidate,
            '-frames:v','1','-threads','1',folder/'thumbnail-preview.jpg')
        # Validate in the temporary directory first, with matching sidecars.
        for p in [folder/'YouTube.txt',folder/'thumbnail-preview.jpg',*folder.glob(PREFIX+'-*.srt')]:
            shutil.copy2(p,tmp/p.name)
        validated=tmp/final.name;candidate.rename(validated)
        check_package(tmp)
        validated.replace(final)
    prepare('ixi-tutorial',folder)
    print('Tutorial:',final,flush=True)
    return final


def latest_complete(root,required=BASE_TAKES):
    for folder in sorted(root.glob('*'),reverse=True):
        if not (folder/(PREFIX+'-hybrid.mp4')).is_file():
            continue
        try:
            for app in required:
                load_take(folder,app)
        except (ValueError,OSError,KeyError,sp.SubprocessError):
            continue
        return folder
    raise ValueError('No complete tutorial with reusable original takes found.')


def copy_takes(source,folder,required):
    """Reuse the exact recorded timing, stereo sound and interaction marks."""
    source=source.expanduser().resolve()
    folder=folder.expanduser().resolve()
    if folder==source or (folder.exists() and any(folder.iterdir())):
        raise ValueError('Choose a new empty directory for the narration revision.')
    for app in required:
        load_take(source,app)
    for app in ORDER:
        try:load_take(source,app)
        except (ValueError,OSError,KeyError,sp.SubprocessError):continue
        raw,manifest=take_paths(source,app)
        new_raw,new_manifest=take_paths(folder,app)
        new_raw.parent.mkdir(parents=True,exist_ok=True)
        try:
            os.link(raw,new_raw)
        except OSError:
            shutil.copy2(raw,new_raw)
        shutil.copy2(manifest,new_manifest)
        marks=raw.parent/'tutorial-marks.json'
        if marks.is_file():
            shutil.copy2(marks,new_raw.parent/marks.name)
    diag=folder/'diagnostics';diag.mkdir(exist_ok=True)
    (diag/'revision-source.json').write_text(json.dumps({'source':str(source)},indent=2)+'\n')
    print('Reusing original tutorial takes from',source,flush=True)
    return folder


def revise_narration(source,folder):
    return render(copy_takes(source,folder,tuple(ORDER)))


def main(args,binary_for):
    p=argparse.ArgumentParser(description=__doc__,prog='record-demo.sh ixi-tutorial')
    p.add_argument('--output',type=Path)
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--resume',type=Path,help='Reuse complete takes and retry only missing ones')
    p.add_argument('--montage',type=Path,help='Render from an existing complete tutorial folder')
    p.add_argument('--revise-narration',nargs='?',const='latest',help='Reuse a completed extended tutorial and create a new edit')
    p.add_argument('--extend',nargs='?',const='latest',help='Reuse both original takes and record only the missing common-features take')
    p.add_argument('--internal-take',choices=tuple(ORDER),help=argparse.SUPPRESS)
    p.add_argument('--binary',type=Path,help=argparse.SUPPRESS)
    a=p.parse_args(args)
    if a.self_test:
        # Keep the optional app automation imports out of the parent process.
        from apps.tutorial import TutorialLaukiGeometry, TAKES
        g=TutorialLaukiGeometry(100,10,1288,984)
        assert len(TRANSLATIONS)==sum(map(len,ORDER.values()))
        assert set(TAKES)==set(ORDER)
        for app,cls in TAKES.items():
            take=object.__new__(cls);take.slug=app
            assert [key for key,action in take.scene_actions()]==list(ORDER[app][1:])
        for card in g.open:
            g.open[card]=False
        for card in g.open:
            g.open[card]=True
            assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
            g.open[card]=False
        print('Tutorial offline checks passed; native rehearsal still required.')
        return
    if a.internal_take:
        from apps.tutorial import TAKES
        TAKES[a.internal_take](a.binary,a.output).run()
        return
    if a.revise_narration:
        if a.resume or a.montage:
            p.error('--revise-narration cannot be combined with --resume or --montage.')
        root=ROOT/'outputs'/'ixi-tutorial'
        source=latest_complete(root,tuple(ORDER)) if a.revise_narration=='latest' else Path(a.revise_narration)
        folder=a.output or root/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-narration')
        revise_narration(source,folder)
        return
    if a.montage:
        render(a.montage.expanduser())
        return
    if a.extend:
        if a.resume or a.montage or a.revise_narration:
            p.error('--extend is a separate operation.')
        root=ROOT/'outputs'/'ixi-tutorial'
        source=latest_complete(root) if a.extend=='latest' else Path(a.extend)
        folder=a.output or root/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-extended')
        folder=copy_takes(source,folder,BASE_TAKES)
    else:
        folder=(a.resume or a.output or ROOT/'outputs'/'ixi-tutorial'/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    if not (a.resume or a.extend) and folder.exists() and any(folder.iterdir()):
        p.error('Choose an empty output folder or use --resume.')
    if (folder/(PREFIX+'-hybrid.mp4')).exists():p.error('Tutorial already completed.')
    folder.mkdir(parents=True,exist_ok=True)
    if a.resume:
        try:recover_common(folder)
        except (ValueError,OSError,KeyError,RuntimeError,sp.SubprocessError) as exc:
            print('Could not safely recover the old common take:',exc,flush=True)
    missing=[]
    for app in ORDER:
        try:load_take(folder,app)
        except (ValueError,OSError,KeyError,sp.SubprocessError):missing.append(app)
    if missing:
        for dep in DEPS:
            if not shutil.which(dep):p.error('Missing command: '+dep+' (see README)')
        if 'lauki-common' in missing:
            try:sp.run(['/usr/bin/python3','-c',"import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk"],check=True)
            except (OSError,sp.SubprocessError):
                p.error('Audio-file drag requires system GTK: sudo apt install python3-gi gir1.2-gtk-3.0')
        binaries={app:binary_for('lauki' if app=='lauki-common' else app,None) for app in missing}
        for app,path in binaries.items():
            if not path.is_file() or not os.access(path,os.X_OK):
                p.error(f'{app}: executable not found: {path}')
        for app,path in binaries.items():
            part=folder/app
            if part.exists():
                part.rename(folder/(app+'-failed-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')))
            cmd=['xvfb-run','-a','-s','-screen 0 1800x1080x24 -nolisten tcp',
                 'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
                 sys.executable,str(ROOT/'record_demo.py'),'ixi-tutorial','--internal-take',app,
                 '--binary',str(path),'--output',str(part)]
            print('Recording tutorial take:',app,'into',part,flush=True)
            sp.run(cmd,check=True)
            load_take(folder,app)
    render(folder)
