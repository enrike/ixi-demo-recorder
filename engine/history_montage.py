"""Edit genuine local demonstration footage into the documentary with genuine app sound under the documentary narration."""
from pathlib import Path
import json
import math
import os
import shutil
import subprocess as sp
import tempfile
from datetime import datetime
from .captions import NARRATED_LAYOUT, read_srt, stamp
from .history_audio import gaps, closest_offset, write_bed

FPS=30
# Old fullscreen caches can contain Chromium's ESC prompt; keep them intact
# but never select them for a new clean montage.
CLASSIC_CACHE='history-classics-windowed-v1'
ROOT=Path(__file__).resolve().parents[1]
# Fresh viewport-only homepage replaces any baked-in Chromium notification.
INTRO_SITE=[('site-ixi-home',0.,'full')]

def classic_clip_name(slug):
    # Invalidate the affected shots only; never use the old blank Crystals or default-grid Lauki.
    return {'crystals':'crystals-visible-v3.mp4','lauki':'lauki-mixed-v2.mp4',
            'viruses':'viruses-populated-v2.mp4'}.get(slug,slug+'.mp4')
# Begin with the historical ports; the contemporary instruments arrive in scene 14.
OPENING=[
    ('classic-spindrum',.32,'full'),('classic-picker',.46,'full'),('classic-funboxes',.45,'detail'),
]
# An instrument appears once, with time to see its action. The early
# historical chapters are deliberately dominated by actual instruments.
PLAN={
    4:[('classic-connector',.38,'full')],
    5:[('classic-lauki',.58,'full'),('classic-slicer',.31,'full')],
    6:[('classic-crystals',.6,'full'),('classic-viruses',.66,'full')],
    7:[('classic-ixiquarks',.20,'full')],
    8:[('classic-grainbox',.40,'full'),('classic-stocksynth',.42,'full')],
    9:[('classic-worms',.67,'detail'),('classic-micworld',.6,'full')],
    12:[('site-thor',.35,'full')],
    14:[('clinamen',.42,'full')],
    15:[('stocksynth',.42,'full'),('lauki',.32,'full')],
    16:[('slicer',.58,'full'),('spindrum',.57,'full')],
    17:[('classic-tree',.37,'full')],
    18:[('ixilang',.35,'full'),('txalaparta',.48,'full')],
    20:[('grainbox',.62,'full')],
}
GAP_PLAN={}

def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def duration(meta):
    return float(meta['format']['duration'])

def narrated(path):
    try:return json.loads((path.parent/'diagnostics/landscape-layout.json').read_text())['layout']==NARRATED_LAYOUT
    except (OSError,ValueError,KeyError):return False

def latest_demo(root,slug):
    if slug.startswith(('classic-','site-')):
        path=root/CLASSIC_CACHE/classic_clip_name(slug.split('-',1)[1])
        if not path.is_file():return None
        try:
            meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
            if (v['width'],v['height'])==(1920,1080) and duration(meta)>10:
                return path,duration(meta),path,[(0.,duration(meta))] if any(x['codec_type']=='audio' for x in meta['streams']) else []
        except (ValueError,KeyError,StopIteration,sp.CalledProcessError):pass
        return None
    candidates=sorted((root/slug).glob('*/*-demo-hybrid.mp4'),key=lambda p:p.stat().st_mtime,reverse=True)
    for path in candidates:
        if not narrated(path):continue
        try:
            meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
            seconds=duration(meta)
            if (v['width'],v['height'])!=(1920,1080) or seconds<=24:continue
            stem=path.parent/'diagnostics/app-audio.m4a'
            if stem.is_file() and abs(duration(probe(stem))-seconds)<.2:
                return path,seconds,stem,[(0.,seconds)]
            # Existing demos: never sample a second narrator. SRTs contain exact speech timings.
            lang=json.loads((path.parent/'diagnostics/landscape-layout.json').read_text()).get('primary_language','en')
            captions=path.with_name(path.name.removesuffix('-hybrid.mp4')+'-'+lang+'.srt')
            safe=[]
            if captions.is_file():
                try:safe=gaps(read_srt(captions),seconds)
                except (OSError,ValueError):pass
            return path,seconds,path,safe
        except (ValueError,KeyError,StopIteration,sp.CalledProcessError):continue
    return None

def plan_cuts(cues,length,available):
    """Use long, unique real shots, keeping the first line and final URL."""
    if len(cues)!=21:raise ValueError('History montage expects the current 21-scene documentary.')
    cuts=[];used=set()
    def add(number,shots,first,last,min_seconds=5.,max_seconds=11.):
        choices=[entry for entry in shots if entry[0] in available and str(available[entry[0]][0]) not in used]
        first=round(first*FPS);last=round(last*FPS)
        if last-first < min_seconds*FPS or not choices:return
        while len(choices)>1 and (last-first)/len(choices)<min_seconds*FPS:choices.pop()
        # Prefer actual footage during the spoken explanation, not only after it.
        last=min(last,first+round(max_seconds*FPS*len(choices)))
        for i,(slug,fraction,mode) in enumerate(choices):
            lo=first+round((last-first)*i/len(choices));hi=first+round((last-first)*(i+1)/len(choices))
            path,seconds,*audio=available[slug]
            if str(path) in used:continue
            classic=slug.startswith(('classic-','site-'))
            left,right=(.7,.7) if classic else (8.,7.)
            hi=min(hi,lo+math.floor((seconds-left-right)*FPS))
            clip=(hi-lo)/FPS
            if clip<min_seconds:continue
            offset=left+(seconds-left-right-clip)*fraction
            audio_source,intervals=audio if audio else (path,[])
            offset=closest_offset(offset,seconds,clip,intervals,left,seconds-right-clip)
            cuts.append(dict(scene=number,app=slug,start_frame=lo,end_frame=hi,source=str(path),
                             source_start=round(offset,3),view=mode,audio_source=str(audio_source),audio_intervals=intervals))
            used.add(str(path))
    opening_start=cues[0][1]+.15
    if 'site-ixi-home' in available:
        # Cover the full opening sentence and at least the reported 0–2s banner.
        opening_start=max(3.2,opening_start)
        add(1,INTRO_SITE,0.,opening_start,1.,20.)
    opening_end=min(30.,cues[3][0]-.5,length-6)
    add(1,OPENING,opening_start,opening_end,5.,8.)
    for number,shots in PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        end=min(next_start-.30,length-6)
        start=a+.15
        # The Thor personal page is shown once, for a readable but brief interval.
        if number==12:
            end=min(end,start+7.)
        if number==18:end=min(next_start,length-6)
        add(number,shots,start,end,5.,11.)
    for number,shots in GAP_PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        add(number,shots,b+.15,min(next_start-.35,length-6),5.,11.)
    return sorted(cuts,key=lambda c:c['start_frame'])

def website_pauses(cues,cuts,frames):
    """Remove only unoccupied, non-spoken web pauses. Features and outro stay."""
    removed=[]
    for i,((_,end,_),(start,_,_)) in enumerate(zip(cues,cues[1:])):
        lo=math.ceil((end+.45)*FPS);hi=math.floor((start-.35)*FPS)
        # Preserve a brief readable view of Enrike's website near the end of chapter 11.
        if i==10:hi=min(hi,math.floor((start-3.5)*FPS))
        hi=min(hi,frames-6*FPS)
        if hi<=lo:continue
        pos=lo
        for c in cuts:
            a=max(lo,c['start_frame']);b=min(hi,c['end_frame'])
            if b<=a:continue
            if a-pos>1.5*FPS:removed.append((pos+8,a-8))
            pos=max(pos,b)
        if hi-pos>1.5*FPS:removed.append((pos+8,hi-8))
    return removed

def keep_ranges(frames,removed):
    cursor=0;out=[]
    for a,b in removed:
        if not cursor<=a<b<=frames:raise ValueError('Invalid pause edit')
        if a>cursor:out.append((cursor,a))
        cursor=b
    if cursor<frames:out.append((cursor,frames))
    return out

def timeline_time(seconds,removed):
    frame=seconds*FPS
    return (frame-sum(max(0,min(frame,b)-a) for a,b in removed))/FPS

def retime_cues(cues,removed,strict=True):
    out=[]
    for a,b,text in cues:
        if strict and any(a*FPS<y and b*FPS>x for x,y in removed):
            raise ValueError('Pause edit would remove spoken words')
        x,y=timeline_time(a,removed),timeline_time(b,removed)
        if y>x:out.append([x,y,text])
    return out

def output_cut(c,removed):
    result=dict(c,original_start_frame=c['start_frame'],original_end_frame=c['end_frame'])
    result.update(start_frame=round(timeline_time(c['start_frame']/FPS,removed)*FPS),
                  end_frame=round(timeline_time(c['end_frame']/FPS,removed)*FPS))
    return result

def audio_edit_filter(keep,mix):
    """Trim stereo on the same integral frame/sample boundaries as the picture."""
    rate=48000
    prefix=('[1:a:0][2:a:0]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.76:level=0:latency=1,' if mix else '[1:a:0]')
    if len(keep)==1 and keep[0][0]==0:
        return prefix.rstrip(',')+'[a]' if mix else '[1:a:0]anull[a]'
    n=len(keep)
    parts=[prefix+'aresample=48000,asplit='+str(n)+''.join(f'[b{i}]' for i in range(n))]
    for i,(a,b) in enumerate(keep):
        count=(b-a)*rate//FPS
        filters=f'atrim=start_sample={a*rate//FPS}:end_sample={b*rate//FPS},asetpts=PTS-STARTPTS'
        fade=min(1680,count//4)
        if i:filters+=f',afade=t=in:ss=0:ns={fade}'
        if i<n-1:filters+=f',afade=t=out:ss={count-fade}:ns={fade}'
        parts.append(f'[b{i}]'+filters+f'[p{i}]')
    parts.append(''.join(f'[p{i}]' for i in range(n))+f'concat=n={n}:v=0:a=1[a]')
    return ';'.join(parts)

def audio_hash(path):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'])

def montage(source,dest,cues,root,report):
    source=Path(source).resolve();dest=Path(dest).resolve();root=Path(root).resolve()
    if source==dest or dest.exists():raise ValueError('Refusing to overwrite montage footage.')
    meta=probe(source);v=next(s for s in meta['streams'] if s['codec_type']=='video')
    if (v['width'],v['height'])!=(1920,1080):raise ValueError('Expected full-height 1080p documentary.')
    length=duration(meta);frames=round(float(v.get('duration',length))*FPS)
    if v.get('r_frame_rate')=='30/1' and str(v.get('nb_frames','')).isdigit():frames=int(v['nb_frames'])
    slugs={s[0] for entries in [INTRO_SITE,OPENING,*PLAN.values(),*GAP_PLAN.values()] for s in entries}
    available={s:x for s in slugs if (x:=latest_demo(root,s))}
    cuts=plan_cuts(cues,length,available)
    if not cuts:raise ValueError('No matching clean horizontal app recordings found in '+str(root))
    removed=website_pauses(cues,cuts,frames)
    keep=keep_ranges(frames,removed)
    expected_frames=sum(b-a for a,b in keep)
    retime_cues(cues,removed)  # verify no narration is removed before rendering
    with tempfile.TemporaryDirectory(prefix='ixi-history-montage-',dir=dest.parent) as tmp:
        tmp=Path(tmp);segments=[];cursor=0
        def segment(path,offset,count,view,scene=0,app=None):
            if count<=0:return
            f=tmp/f'{len(segments):03}.mp4'
            # After seeking, timestamp rounding can leave the tail one frame
            # short. Extend by at most two frames, capped by -frames:v below.
            # A genuinely truncated/short source still fails the count check.
            filt='fps=30,setsar=1,tpad=stop_mode=clone:stop=2'
            if view=='detail':
                # A closer center crop of the phone recording and stronger
                # detail zoom for the unusually wide moving fields.
                cw,ch=(960,540) if app=='txalaparta' else (1280,720) if app=='clinamen' else (1440,810)
                filt=f'crop={cw}:{ch}:(iw-ow)/2:(ih-oh)/2,scale=1920:1080:flags=lanczos,'+filt
            if app and app.startswith('classic-'):
                names={'crystals':'SoundCrystals','funboxes':'FunBoxes','micworld':'micWorld','stocksynth':'StockSynth','spindrum':'SpinDrum','grainbox':'grainBox','ixiquarks':'ixiQuarks'}
                slug=app[8:]
                label=names.get(slug,slug.capitalize())+(' - archive screenshot' if slug=='ixiquarks' else ' - classic version')
                filt+=f",drawtext=text='{label}':fontcolor=white:fontsize=28:box=1:boxcolor=black@0.60:boxborderw=9:x=32:y=32"
            ff('-ss',f'{offset:.6f}','-i',path,'-map','0:v:0','-an','-vf',filt,
               '-frames:v',count,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
               '-pix_fmt','yuv420p','-video_track_timescale','90000',f)
            actual=int(next(s for s in probe(f)['streams'] if s['codec_type']=='video')['nb_frames'])
            if actual!=count:raise RuntimeError(f'Montage shot has {actual} frames, expected {count}: {path}')
            segments.append((f,count))
        def website_segment(lo,hi):
            for a,b in keep:
                start=max(a,lo);end=min(b,hi)
                if end>start:segment(source,start/FPS,end-start,'full')
        for cut in cuts:
            lo,hi=cut['start_frame'],cut['end_frame']
            if lo<cursor or hi>frames:raise ValueError('Overlapping or out-of-range history shots.')
            website_segment(cursor,lo)
            if any(lo<b and hi>a for a,b in removed):raise ValueError('Pause overlaps an app shot')
            print(f"History cutaway: {cut['app']} ({cut['view']}) at {lo/FPS:.1f}s",flush=True)
            segment(cut['source'],cut['source_start'],hi-lo,cut['view'],cut['scene'],cut['app'])
            cursor=hi
        website_segment(cursor,frames)
        playlist=tmp/'parts.txt';playlist.write_text(''.join(f"file '{p.name}'\nduration {count/FPS:.9f}\n" for p,count in segments))
        result=tmp/'result.mp4'
        bed=tmp/'app-audio.wav'
        audio_seconds=write_bed(bed,cuts,cues,length,FPS)
        if audio_seconds or removed:
            inputs=['-f','concat','-safe','0','-i',playlist,'-i',source]
            if audio_seconds:inputs+=['-i',bed]
            ff(*inputs,'-filter_complex',audio_edit_filter(keep,bool(audio_seconds)),
               '-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',result)
        else:
            ff('-f','concat','-safe','0','-i',playlist,'-i',source,'-map','0:v:0','-map','1:a:0',
               '-c','copy','-movflags','+faststart',result)
        result_meta=probe(result)
        result_video=next(x for x in result_meta['streams'] if x['codec_type']=='video')
        result_audio=next(x for x in result_meta['streams'] if x['codec_type']=='audio')
        if (int(result_video['nb_frames'])!=expected_frames or abs(duration(result_meta)-expected_frames/FPS)>.12
            or result_audio.get('channels')!=2 or (not audio_seconds and not removed and audio_hash(result)!=audio_hash(source))):
            raise RuntimeError('Montage altered documentary duration or stereo. Original retained.')
        result.replace(dest)
    cuts=[output_cut(c,removed) for c in cuts]
    Path(report).write_text(json.dumps({'source':str(source),'cuts':cuts,
        'removed_pauses':removed,'original_duration':length,'output_duration':expected_frames/FPS,
        'seconds_of_cutaways':sum((x['end_frame']-x['start_frame'])/FPS for x in cuts),
        'seconds_of_app_audio':round(audio_seconds,2),'missing_apps':sorted(slugs-set(available))},indent=2)+'\n')
    return cuts

def demos_root():
    return Path(os.environ.get('IXI_HISTORY_DEMOS_ROOT',str(ROOT/'outputs'))).expanduser().resolve()

HISTORY_VIDEO='ixi-history-demo-hybrid.mp4'
WEBSITE_BASE='history-website-only.mp4'

def save_website_base(source,diag):
    """Keep the original narrated picture/audio independently of the edited result.

    A hard link normally costs no extra copy. On other filesystems use an
    atomic copy. Replacing the render candidate can never replace this base.
    """
    source=Path(source).resolve();diag=Path(diag)
    diag.mkdir(parents=True,exist_ok=True)
    target=diag/WEBSITE_BASE
    if source==target.resolve():return target
    with tempfile.TemporaryDirectory(prefix='.website-base-',dir=diag) as tmp:
        pending=Path(tmp)/WEBSITE_BASE
        try:os.link(source,pending)
        except OSError:shutil.copyfile(source,pending)
        pending.replace(target)
    return target

def website_source(folder,base,seen=None):
    """Resolve the unedited master of a run, including older montage reports."""
    folder=Path(folder).resolve();base=Path(base).resolve()
    seen=set() if seen is None else seen
    if folder in seen:return None
    seen.add(folder)
    video=folder/HISTORY_VIDEO
    diag=folder/'diagnostics';master=diag/WEBSITE_BASE;report=diag/'history-montage.json'
    if narrated(video):
        if master.is_file():return master,folder
        if video.is_file() and not report.exists():return video,folder
    if report.is_file():
        try:
            old=Path(json.loads(report.read_text())['source']).expanduser()
        except (OSError,ValueError,TypeError,KeyError):return None
        # Older reports may point at an overwritten temporary candidate.
        # Only follow recognizable completed runs, never mix an edited video again.
        parent=old.parent.parent if old.parent.name=='diagnostics' else old.parent
        for location in (parent,base/parent.name):
            found=website_source(location,base,seen)
            if found:return found
    return None

def find_website_source(base,requested='latest'):
    base=Path(base).resolve()
    if requested=='latest':
        paths=[]
        for folder in base.glob('*'):
            if not folder.is_dir():continue
            found=website_source(folder,base)
            if found:paths.append(found)
        if paths:
            return max(paths,key=lambda entry:entry[0].stat().st_mtime)
    else:
        chosen=Path(requested).expanduser().resolve()
        if chosen.is_file():
            if chosen.name==HISTORY_VIDEO:chosen=chosen.parent
            elif chosen.name==WEBSITE_BASE and chosen.parent.name=='diagnostics':chosen=chosen.parent.parent
            else:raise ValueError('Choose an ixi-history run directory or its documentary MP4.')
        found=website_source(chosen,base)
        if found:return found
    hint='No unedited narrated history master found. Run ./record-demo.sh ixi-history once (keeps a reusable website master); then --montage can reuse it.'
    if any(base.glob('*/diagnostics/partial-capture.mkv')):
        hint+=' If a complete failed capture is available, try ./record-demo.sh ixi-history --recover [run directory] first.'
    raise ValueError(hint)

LANGS=('en','es','is','eu')

def original_tracks(folder):
    folder=Path(folder)
    saved=[folder/'diagnostics'/f'history-base-{lang}.srt' for lang in LANGS]
    if all(p.is_file() for p in saved):return saved
    # In older builds montages had exactly the original timing.
    report=folder/'diagnostics/history-montage.json'
    if report.is_file() and json.loads(report.read_text()).get('removed_pauses'):
        raise ValueError('Original subtitle timings missing from the shortened run.')
    return [folder/f'ixi-history-demo-{lang}.srt' for lang in LANGS]

def preserve_tracks(srt,diag):
    for lang,p in zip(LANGS,srt):
        target=Path(diag)/f'history-base-{lang}.srt'
        if p.resolve()!=target.resolve():shutil.copyfile(p,target)
    return [Path(diag)/f'history-base-{lang}.srt' for lang in LANGS]

def write_montage_tracks(srt,folder,removed):
    # Parse and validate every language before replacing any delivery track.
    out=[]
    for lang,path in zip(LANGS,srt):
        cues=retime_cues(read_srt(path),removed)
        out.append((Path(folder)/f'ixi-history-demo-{lang}.srt',
                    '\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n'
                              for i,(a,b,text) in enumerate(cues,1))))
    for path,text in out:path.write_text(text,encoding='utf-8')

def edit_existing(requested='latest'):
    base=ROOT/'outputs'/'ixi-history'
    # Accept an explicit original or a previous montage directory. Never
    # feed an earlier montage (with mixed app audio) back into the editor.
    if requested=='latest' and demos_root()!=ROOT/'outputs':
        try:source,old=find_website_source(demos_root()/'ixi-history')
        except ValueError:source,old=find_website_source(base)
    else:source,old=find_website_source(base,requested)
    srt=original_tracks(old)
    if not all(p.is_file() for p in srt) or not (old/'YouTube.txt').is_file():raise ValueError('Original metadata or subtitles are missing.')
    cues=read_srt(srt[0])
    dest=base/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-montage')
    dest.mkdir(parents=True,exist_ok=False)
    diag=dest/'diagnostics';diag.mkdir()
    video=dest/HISTORY_VIDEO
    try:
        # Keep a reusable original alongside every new edit, including when
        # the user moves or renames the output folder.
        master=save_website_base(source,diag)
        saved=preserve_tracks(srt,diag)
        from .history_classics import ensure_classics
        ensure_classics(demos_root())
        if not latest_demo(demos_root(),'site-ixi-home'):
            raise ValueError('Clean homepage capture missing; rerun with IXI_CAPTURE_CLASSICS=1 and check the browser capture log.')
        cuts=montage(master,video,cues,demos_root(),diag/'history-montage.json')
        removed=json.loads((diag/'history-montage.json').read_text())['removed_pauses']
        write_montage_tracks(saved,dest,removed)
        for p in [old/'YouTube.txt',old/'diagnostics/landscape-layout.json']:
            shutil.copyfile(p,(diag if p.suffix=='.json' else dest)/p.name)
        ff('-ss',f'{cuts[len(cuts)//2]["start_frame"]/FPS+0.5:.3f}','-i',video,'-frames:v','1',dest/'thumbnail-preview.jpg')
    except Exception:
        shutil.rmtree(dest)
        raise
    print('History montage:',video,flush=True)
    return video
