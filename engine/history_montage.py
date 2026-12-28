"""Edit genuine local demonstration footage into the documentary with genuine app sound under the documentary narration."""
from pathlib import Path
import json
import os
import shutil
import subprocess as sp
import tempfile
from datetime import datetime
from .captions import NARRATED_LAYOUT, read_srt
from .history_audio import gaps, closest_offset, write_bed

FPS=30
# Old fullscreen caches can contain Chromium's ESC prompt; keep them intact
# but never select them for a new clean montage.
CLASSIC_CACHE='history-classics-windowed-v1'
ROOT=Path(__file__).resolve().parents[1]
# Begin with the historical ports; the contemporary instruments arrive in scene 14.
OPENING=[
    ('classic-spindrum',.32,'detail'),('classic-lauki',.58,'detail'),
    ('classic-grainbox',.40,'detail'),('classic-slicer',.31,'detail'),
    ('classic-picker',.46,'detail'),('classic-connector',.38,'detail'),
    ('classic-ixiquarks',.20,'full'),('classic-funboxes',.45,'detail'),
]
PLAN={
    4:[('classic-picker',.65,'full'),('classic-connector',.65,'full')],
    5:[('classic-lauki',.45,'full'),('classic-spindrum',.25,'full'),('classic-slicer',.42,'full')],
    7:[('classic-ixiquarks',.35,'full'),('classic-ixiquarks',.55,'detail')],
    8:[('classic-grainbox',.65,'full'),('classic-connector',.55,'detail')],
    14:[('clinamen',.42,'detail'),('stocksynth',.42,'full'),('grainbox',.40,'detail')],
    15:[('slicer',.47,'detail'),('spindrum',.68,'full')],
    16:[('slicer',.58,'detail'),('lauki',.7,'detail'),('spindrum',.57,'full'),
        ('stocksynth',.65,'detail'),('grainbox',.62,'full')],
    17:[('classic-picker',.72,'detail'),('classic-grainbox',.7,'detail'),('classic-viruses',.66,'full')],
    18:[('ixilang',.35,'full'),('ixilang',.65,'detail'),('txalaparta',.48,'full')],
    20:[('clinamen',.65,'full'),('grainbox',.79,'detail'),('spindrum',.85,'detail')],
}
GAP_PLAN={
    6:[('classic-crystals',.6,'detail')],
    9:[('classic-worms',.67,'detail'),('classic-funboxes',.67,'detail')],
    10:[('classic-picker',.63,'detail')],
    11:[('classic-micworld',.6,'full')],
    12:[('classic-grainbox',.72,'detail')],
    13:[('classic-connector',.75,'detail')],
    19:[('classic-ixiquarks',.83,'detail'),('classic-slicer',.72,'detail')],
}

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
    if slug.startswith('classic-'):
        path=root/CLASSIC_CACHE/(slug[8:]+'.mp4')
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
    """Preserve the spoken opening, prioritize real apps, and fill voice gaps."""
    if len(cues)!=21:raise ValueError('History montage expects the current 21-scene documentary.')
    cuts=[]
    def add(number,shots,first,last,min_seconds=1.8):
        choices=[entry for entry in shots if entry[0] in available]
        first=round(first*FPS);last=round(last*FPS)
        if last-first < min_seconds*FPS or not choices:return
        while len(choices)>1 and (last-first)/len(choices)<min_seconds*FPS:choices.pop()
        for i,(slug,fraction,mode) in enumerate(choices):
            lo=first+round((last-first)*i/len(choices));hi=first+round((last-first)*(i+1)/len(choices))
            path,seconds,*audio=available[slug]
            clip=(hi-lo)/FPS
            classic=slug.startswith('classic-')
            left,right=(1.,1.) if classic else (8.,7.)
            if seconds<clip+left+right:continue
            offset=left+(seconds-left-right-clip)*fraction
            audio_source,intervals=audio if audio else (path,[])
            offset=closest_offset(offset,seconds,clip,intervals,left,seconds-right-clip)
            cuts.append(dict(scene=number,app=slug,start_frame=lo,end_frame=hi,source=str(path),
                             source_start=round(offset,3),view=mode,audio_source=str(audio_source),audio_intervals=intervals))
    # Do not obscure the first sentence or overlap the first instrument chapter.
    opening_start=cues[0][1]+.15
    opening_end=min(30.,cues[3][0]-.5,length-6)
    count=sum(1 for slug,_,_ in OPENING if slug in available)
    opening_end=min(opening_end,opening_start+3.2*count)
    add(1,OPENING,opening_start,opening_end,1.65)
    for number,shots in PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        end=min(next_start-.35,length-6)
        count=sum(1 for slug,_,_ in shots if slug in available)
        start=max(a+1.5,end-4.3*count)
        if number==18 and count:
            start=a;end=min(next_start,length-6)
        add(number,shots,start,end)
    for number,shots in GAP_PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        end=min(next_start-.35,length-6)
        count=sum(1 for slug,_,_ in shots if slug in available)
        start=max(b+.12,end-3.5*count)
        add(number,shots,start,end)
    return sorted(cuts,key=lambda c:c['start_frame'])

def audio_hash(path):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c:a','copy','-f','hash','-hash','sha256','-'])

def montage(source,dest,cues,root,report):
    source=Path(source).resolve();dest=Path(dest).resolve();root=Path(root).resolve()
    if source==dest or dest.exists():raise ValueError('Refusing to overwrite montage footage.')
    meta=probe(source);v=next(s for s in meta['streams'] if s['codec_type']=='video')
    if (v['width'],v['height'])!=(1920,1080):raise ValueError('Expected full-height 1080p documentary.')
    length=duration(meta);frames=round(float(v.get('duration',length))*FPS)
    if v.get('r_frame_rate')=='30/1' and str(v.get('nb_frames','')).isdigit():frames=int(v['nb_frames'])
    slugs={s[0] for entries in [OPENING,*PLAN.values(),*GAP_PLAN.values()] for s in entries}
    available={s:x for s in slugs if (x:=latest_demo(root,s))}
    cuts=plan_cuts(cues,length,available)
    if not cuts:raise ValueError('No matching clean horizontal app recordings found in '+str(root))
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
                names={'funboxes':'FunBoxes','micworld':'micWorld','stocksynth':'StockSynth','spindrum':'SpinDrum','grainbox':'grainBox','ixiquarks':'ixiQuarks'}
                slug=app[8:]
                label=names.get(slug,slug.capitalize())+(' - archive screenshot' if slug=='ixiquarks' else ' - classic version')
                filt+=f",drawtext=text='{label}':fontcolor=white:fontsize=28:box=1:boxcolor=black@0.60:boxborderw=9:x=32:y=32"
            ff('-ss',f'{offset:.6f}','-i',path,'-map','0:v:0','-an','-vf',filt,
               '-frames:v',count,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
               '-pix_fmt','yuv420p','-video_track_timescale','90000',f)
            actual=int(next(s for s in probe(f)['streams'] if s['codec_type']=='video')['nb_frames'])
            if actual!=count:raise RuntimeError(f'Montage shot has {actual} frames, expected {count}: {path}')
            segments.append((f,count))
        for cut in cuts:
            lo,hi=cut['start_frame'],cut['end_frame']
            if lo<cursor or hi>frames:raise ValueError('Overlapping or out-of-range history shots.')
            segment(source,cursor/FPS,lo-cursor,'full')
            print(f"History cutaway: {cut['app']} ({cut['view']}) at {lo/FPS:.1f}s",flush=True)
            segment(cut['source'],cut['source_start'],hi-lo,cut['view'],cut['scene'],cut['app'])
            cursor=hi
        segment(source,cursor/FPS,frames-cursor,'full')
        playlist=tmp/'parts.txt';playlist.write_text(''.join(f"file '{p.name}'\nduration {count/FPS:.9f}\n" for p,count in segments))
        result=tmp/'result.mp4'
        bed=tmp/'app-audio.wav'
        audio_seconds=write_bed(bed,cuts,cues,length,FPS)
        if audio_seconds:
            ff('-f','concat','-safe','0','-i',playlist,'-i',source,'-i',bed,
               '-filter_complex','[1:a:0][2:a:0]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.76:level=0:latency=1[a]',
               '-map','0:v:0','-map','[a]','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',result)
        else:
            ff('-f','concat','-safe','0','-i',playlist,'-i',source,'-map','0:v:0','-map','1:a:0',
               '-c','copy','-movflags','+faststart',result)
        result_meta=probe(result)
        result_video=next(x for x in result_meta['streams'] if x['codec_type']=='video')
        result_audio=next(x for x in result_meta['streams'] if x['codec_type']=='audio')
        if (int(result_video['nb_frames'])!=frames or abs(duration(result_meta)-length)>.12
            or result_audio.get('channels')!=2 or (not audio_seconds and audio_hash(result)!=audio_hash(source))):
            raise RuntimeError('Montage altered documentary duration or stereo. Original retained.')
        result.replace(dest)
    Path(report).write_text(json.dumps({'source':str(source),'cuts':cuts,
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

def edit_existing(requested='latest'):
    base=ROOT/'outputs'/'ixi-history'
    # Accept an explicit original or a previous montage directory. Never
    # feed an earlier montage (with mixed app audio) back into the editor.
    if requested=='latest' and demos_root()!=ROOT/'outputs':
        try:source,old=find_website_source(demos_root()/'ixi-history')
        except ValueError:source,old=find_website_source(base)
    else:source,old=find_website_source(base,requested)
    srt=[old/f'ixi-history-demo-{lang}.srt' for lang in ('en','es','is','eu')]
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
        from .history_classics import ensure_classics
        ensure_classics(demos_root())
        cuts=montage(master,video,cues,demos_root(),diag/'history-montage.json')
        for p in srt+[old/'YouTube.txt',old/'diagnostics/landscape-layout.json']:
            shutil.copyfile(p,(diag if p.suffix=='.json' else dest)/p.name)
        ff('-ss',f'{cuts[len(cuts)//2]["start_frame"]/FPS+0.5:.3f}','-i',video,'-frames:v','1',dest/'thumbnail-preview.jpg')
    except Exception:
        shutil.rmtree(dest)
        raise
    print('History montage:',video,flush=True)
    return video
