"""Edit genuine local demonstration footage into the documentary without touching audio."""
from pathlib import Path
import json
import os
import shutil
import subprocess as sp
import tempfile
from datetime import datetime
from .captions import NARRATED_LAYOUT, read_srt

FPS=30
ROOT=Path(__file__).resolve().parents[1]
# Scene numbers in the history script. A full shot establishes the instrument;
# a detail shot crops the real moving interface (never an artificial mockup).
PLAN={
    4:[('lauki',.38,'detail')],
    5:[('lauki',.54,'full'),('spindrum',.48,'full'),('slicer',.42,'full')],
    8:[('ixilang',.35,'full')],
    10:[('txalaparta',.48,'full')],
    14:[('clinamen',.42,'detail'),('stocksynth',.42,'full')],
    15:[('grainbox',.47,'detail'),('spindrum',.68,'detail')],
    16:[('slicer',.58,'detail'),('lauki',.7,'detail'),('spindrum',.57,'full'),
        ('stocksynth',.65,'detail'),('grainbox',.62,'full')],
    18:[('ixilang',.62,'detail'),('fishtank',.7,'full')],
    20:[('clinamen',.65,'full'),('lauki',.79,'detail')],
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
    candidates=sorted((root/slug).glob('*/*-demo-hybrid.mp4'),key=lambda p:p.stat().st_mtime,reverse=True)
    for path in candidates:
        if not narrated(path):continue
        try:
            meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
            if (v['width'],v['height'])==(1920,1080) and duration(meta)>24:return path,duration(meta)
        except (ValueError,KeyError,StopIteration,sp.CalledProcessError):continue
    return None

def plan_cuts(cues,length,available):
    """Keep the website's establishment shot and closing URL; fill gaps with real clips."""
    if len(cues)!=21:raise ValueError('History montage expects the current 21-scene documentary.')
    cuts=[]
    for number,shots in PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        end=min(next_start-.5,length-6)
        choices=[entry for entry in shots if entry[0] in available]
        if not choices:continue
        start=max(a+2.5,end-min(4.5*len(choices),max(0,next_start-a-3)))
        first=round(start*FPS);last=round(end*FPS)
        if last-first < 2*FPS:continue
        while len(choices)>1 and (last-first)/len(choices)<2*FPS:choices.pop()
        for i,(slug,fraction,mode) in enumerate(choices):
            lo=first+round((last-first)*i/len(choices));hi=first+round((last-first)*(i+1)/len(choices))
            path,seconds=available[slug]
            # Ignore intro and closing (which includes a permanently visible URL).
            clip=(hi-lo)/FPS
            if seconds<clip+15:continue
            offset=8+(seconds-8-7-clip)*fraction
            cuts.append(dict(scene=number,app=slug,start_frame=lo,end_frame=hi,source=str(path),
                             source_start=round(offset,3),view=mode))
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
    slugs={s[0] for entries in PLAN.values() for s in entries}
    available={s:x for s in slugs if (x:=latest_demo(root,s))}
    cuts=plan_cuts(cues,length,available)
    if not cuts:raise ValueError('No matching clean horizontal app recordings found in '+str(root))
    with tempfile.TemporaryDirectory(prefix='ixi-history-montage-',dir=dest.parent) as tmp:
        tmp=Path(tmp);segments=[];cursor=0
        def segment(path,offset,count,view,scene=0):
            if count<=0:return
            f=tmp/f'{len(segments):03}.mp4'
            # After seeking, timestamp rounding can leave the tail one frame
            # short. Extend by at most two frames, capped by -frames:v below.
            # A genuinely truncated/short source still fails the count check.
            filt='fps=30,setsar=1,tpad=stop_mode=clone:stop=2'
            if view=='detail':filt='crop=1440:810:(iw-ow)/2:(ih-oh)/2,scale=1920:1080:flags=lanczos,'+filt
            # Explicitly label current versions when illustrating the historical era.
            if scene and scene<14:
                filt+=f",drawtext=text='Current version':fontcolor=white:fontsize=28:box=1:boxcolor=black@0.60:boxborderw=9:x=32:y=32"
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
            segment(cut['source'],cut['source_start'],hi-lo,cut['view'],cut['scene'])
            cursor=hi
        segment(source,cursor/FPS,frames-cursor,'full')
        playlist=tmp/'parts.txt';playlist.write_text(''.join(f"file '{p.name}'\nduration {count/FPS:.9f}\n" for p,count in segments))
        result=tmp/'result.mp4'
        ff('-f','concat','-safe','0','-i',playlist,'-i',source,'-map','0:v:0','-map','1:a:0',
           '-c','copy','-movflags','+faststart',result)
        result_meta=probe(result)
        result_video=next(x for x in result_meta['streams'] if x['codec_type']=='video')
        if int(result_video['nb_frames'])!=frames or abs(duration(result_meta)-length)>.12 or audio_hash(result)!=audio_hash(source):
            raise RuntimeError('Montage altered documentary duration or audio. Original retained.')
        result.replace(dest)
    Path(report).write_text(json.dumps({'source':str(source),'cuts':cuts,
        'seconds_of_cutaways':sum((x['end_frame']-x['start_frame'])/FPS for x in cuts),
        'missing_apps':sorted(slugs-set(available))},indent=2)+'\n')
    return cuts

def demos_root():
    return Path(os.environ.get('IXI_HISTORY_DEMOS_ROOT',str(ROOT/'outputs'))).expanduser().resolve()

def edit_existing(requested='latest'):
    base=ROOT/'outputs'/'ixi-history'
    if requested=='latest':
        paths=[p for p in base.glob('*/ixi-history-demo-hybrid.mp4')
               if narrated(p) and not (p.parent/'diagnostics/history-montage.json').exists()]
        if not paths:raise ValueError('No finished narrated website-only history found.')
        source=max(paths,key=lambda p:p.stat().st_mtime)
    else:
        source=Path(requested).expanduser().resolve()
        if source.is_dir():source=source/'ixi-history-demo-hybrid.mp4'
    if not source.is_file() or source.name!='ixi-history-demo-hybrid.mp4' or not narrated(source):
        raise ValueError('Choose a completed narrated history MP4.')
    old=source.parent
    if (old/'diagnostics/history-montage.json').exists():raise ValueError('Choose the original website-only recording.')
    srt=[old/f'ixi-history-demo-{lang}.srt' for lang in ('en','es','is','eu')]
    if not all(p.is_file() for p in srt) or not (old/'YouTube.txt').is_file():raise ValueError('Original metadata or subtitles are missing.')
    cues=read_srt(srt[0])
    dest=base/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-montage')
    dest.mkdir(parents=True,exist_ok=False)
    diag=dest/'diagnostics';diag.mkdir()
    video=dest/source.name
    try:
        cuts=montage(source,video,cues,demos_root(),diag/'history-montage.json')
        for p in srt+[old/'YouTube.txt',old/'diagnostics/landscape-layout.json']:
            shutil.copyfile(p,(diag if p.suffix=='.json' else dest)/p.name)
        ff('-ss',f'{cuts[len(cuts)//2]["start_frame"]/FPS+0.5:.3f}','-i',video,'-frames:v','1',dest/'thumbnail-preview.jpg')
    except Exception:
        shutil.rmtree(dest)
        raise
    print('History montage:',video,flush=True)
    return video
