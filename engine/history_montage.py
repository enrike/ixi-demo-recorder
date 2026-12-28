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
# The very first spoken sentence establishes the actual website. Then show
# a brisk visual overture of the present-day instruments, returning around 30s.
OPENING=[
    ('clinamen',.28,'detail'),('lauki',.25,'detail'),('spindrum',.32,'detail'),
    ('slicer',.31,'detail'),('stocksynth',.31,'detail'),('grainbox',.27,'detail'),
    ('fishtank',.25,'detail'),('ixilang',.25,'detail'),('txalaparta',.32,'detail'),
]
# Instrument-specific chapters can show moving interfaces while the narration
# is speaking. Full shots establish each instrument, details reveal its action.
PLAN={
    4:[('lauki',.38,'detail'),('fishtank',.51,'detail'),('clinamen',.35,'full')],
    5:[('lauki',.54,'full'),('spindrum',.48,'detail'),('slicer',.42,'full')],
    8:[('ixilang',.35,'full'),('ixilang',.49,'detail')],
    10:[('txalaparta',.48,'full'),('txalaparta',.68,'detail')],
    14:[('clinamen',.42,'detail'),('stocksynth',.42,'full'),('grainbox',.40,'detail')],
    15:[('grainbox',.47,'detail'),('spindrum',.68,'detail'),('lauki',.62,'full')],
    16:[('slicer',.58,'detail'),('lauki',.7,'detail'),('spindrum',.57,'full'),
        ('stocksynth',.65,'detail'),('grainbox',.62,'full')],
    18:[('ixilang',.62,'detail'),('fishtank',.7,'full'),('fishtank',.76,'detail')],
    20:[('clinamen',.65,'full'),('lauki',.79,'detail'),('fishtank',.85,'detail')],
}
# Historical archive/person chapters retain the website during their spoken
# text. Contemporary cutaways in the pauses are identified as current versions.
GAP_PLAN={
    6:[('spindrum',.39,'detail'),('lauki',.47,'detail')],
    7:[('grainbox',.35,'detail'),('stocksynth',.36,'detail')],
    9:[('fishtank',.57,'detail'),('ixilang',.53,'detail')],
    11:[('txalaparta',.76,'detail'),('clinamen',.50,'detail')],
    12:[('ixilang',.72,'detail')],
    13:[('clinamen',.58,'detail'),('spindrum',.72,'detail')],
    17:[('fishtank',.63,'detail'),('ixilang',.81,'detail')],
    19:[('lauki',.83,'detail'),('slicer',.72,'detail')],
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
            path,seconds=available[slug]
            clip=(hi-lo)/FPS
            if seconds<clip+15:continue
            offset=8+(seconds-8-7-clip)*fraction
            cuts.append(dict(scene=number,app=slug,start_frame=lo,end_frame=hi,source=str(path),
                             source_start=round(offset,3),view=mode))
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
                cw,ch=(960,540) if app=='txalaparta' else (1280,720) if app in ('fishtank','clinamen') else (1440,810)
                filt=f'crop={cw}:{ch}:(iw-ow)/2:(ih-oh)/2,scale=1920:1080:flags=lanczos,'+filt
            # Explicitly label current versions when illustrating the historical era.
            if scene and (scene<14 or scene in GAP_PLAN):
                names={'ixilang':'ixi lang','fishtank':'FishTank','stocksynth':'StockSynth','grainbox':'GrainBox','spindrum':'SpinDrum'}
                label=names.get(app,app.capitalize())+' - current version'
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
