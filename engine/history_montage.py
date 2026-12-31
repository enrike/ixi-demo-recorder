"""Edit genuine local demonstration footage into the documentary with genuine app sound under the documentary narration."""
from pathlib import Path
import json
import math
import os
import shutil
import subprocess as sp
import tempfile
from datetime import datetime
from .captions import NARRATED_LAYOUT, INSTRUMENT_LAYOUT, read_srt, stamp, END_URL
from .history_audio import audio_activity, closest_offset, write_bed
from .history_assets import LIVE_IXIQUARKS_CACHE
from .history_bausola import chapter_cues, credit_bounds
from .history_dru import NAME as DRU_CACHE
from .history_policy import POLICY_FILE, is_mobile_txalaparta, require_music_free_master

FPS=30
MIN_WEBSITE_FRAMES=round(2.5*FPS)
# Make the next instrument visible just before its spoken chapter. This
# avoids a fraction of a sentence landing on an otherwise silent website.
CHAPTER_LEAD=.35
SPEECH_TAIL=.45
# Old fullscreen caches can contain Chromium's ESC prompt; keep them intact
# but never select them for a new clean montage.
CLASSIC_CACHE='history-classics-windowed-v1'
ROOT=Path(__file__).resolve().parents[1]
# Fresh viewport-only homepage replaces any baked-in Chromium notification.
INTRO_SITE=[('site-ixi-home',0.,'full')]

def classic_clip_name(slug):
    # Invalidate the affected shots only; never use the old blank Crystals or default-grid Lauki.
    return {'crystals':'crystals-visible-v3.mp4','lauki':'lauki-mixed-v2.mp4',
            'viruses':'viruses-populated-v2.mp4','slicer':'slicer-gestures-v2.mp4',
            'ixiquarks':'ixiquarks-motion-inset-v3.mp4','sonic-writing':'sonic-writing-cover.mp4',
            'ixi-home':'ixi-home-site-v2.mp4','threnoscope':'threnoscope-owner-still-v1.mp4','dru':DRU_CACHE}.get(slug,slug+'.mp4')
# Begin with the historical ports; the contemporary instruments arrive in scene 14.
OPENING=[
    ('classic-spindrum',.32,'full'),('classic-picker',.46,'full'),('classic-funboxes',.45,'detail'),
]
# An instrument appears once, with time to see its action. The early
# historical chapters are deliberately dominated by actual instruments.
PLAN={
    4:[('classic-connector',.38,'full'),('classic-grainbox',.40,'full')],
    5:[('classic-lauki',.58,'full'),('classic-slicer',.31,'full')],
    6:[('classic-crystals',.6,'full'),('classic-viruses',.66,'full')],
    7:[('classic-ixiquarks',.20,'full')],
    8:[('ixilang',.35,'full')],
    9:[('fishtank',.30,'full'),('classic-worms',.67,'detail'),('classic-micworld',.6,'full')],
    12:[('site-threnoscope',0.,'full'),('site-sonic-writing',0.,'full')],
    13:[('site-thor',.35,'full')],
    14:[('clinamen',.42,'full'),('grainbox',.62,'full')],
    15:[('slicer',.36,'full'),('lauki',.32,'full'),('spindrum',.57,'full'),('stocksynth',.42,'full')],
    16:[('classic-stocksynth',.42,'full'),('classic-tree',.37,'full')],
    17:[('txalaparta',.48,'full')],
}
GAP_PLAN={}

def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)

def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))

def duration(meta):
    return float(meta['format']['duration'])

def landscape_layout(path):
    try:return json.loads((path.parent/'diagnostics/landscape-layout.json').read_text())['layout']
    except (OSError,ValueError,KeyError):return None

def narrated(path):
    return landscape_layout(path)==NARRATED_LAYOUT

def audible_interior(path,seconds):
    """Reject tracks audible only at opening/closing, not in usable cutaways."""
    return sum(max(0.,min(b,seconds-7.)-max(a,8.)) for a,b in audio_activity(path))>=2.


def short_history_demo(root,slug):
    """A dedicated short, un-narrated full-interface capture, not a narrated MP4."""
    paths=sorted((root/'history-clips'/slug).glob('*/diagnostics/history-source.mkv'),
                 key=lambda p:p.stat().st_mtime,reverse=True)
    for path in paths:
        try:
            marker=json.loads((path.parent/'history-source.json').read_text())
            if marker.get('source')!='real-short-performance' or marker.get('narration') is not False:continue
            if slug=='txalaparta' and not is_mobile_txalaparta(path.parent):continue
            meta=probe(path);seconds=duration(meta)
            v=next(x for x in meta['streams'] if x['codec_type']=='video')
            a=next(x for x in meta['streams'] if x['codec_type']=='audio')
            if v.get('width',0)<300 or v.get('height',0)<300 or seconds<25 or a.get('channels')!=2:continue
            # Dedicated takes are raw, never the social edit. Reject any
            # portrait source except the actual mobile Txalaparta viewport.
            if slug=='txalaparta':
                if v['height']<=v['width']:continue
            elif v['width']<=v['height']:continue
            if slug in ('fishtank','ixilang') and (v['width'],v['height'])!=(1280,720):continue
            if abs(float(marker['duration'])-seconds)>.2 or not audible_interior(path,seconds):continue
            return path,seconds,path,[(0.,seconds)]
        except (ValueError,TypeError,KeyError,StopIteration,OSError,sp.CalledProcessError):continue
    return None


def latest_demo(root,slug):
    if slug.startswith(('classic-','site-')):
        path=root/CLASSIC_CACHE/classic_clip_name(slug.split('-',1)[1])
        local=root/CLASSIC_CACHE/LIVE_IXIQUARKS_CACHE
        if slug=='classic-ixiquarks' and local.is_file():path=local
        if not path.is_file():return None
        try:
            meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
            if (v['width'],v['height'])==(1920,1080) and duration(meta)>10:
                # Historical film and book/website images contribute picture only.
                audio=not slug.startswith('site-') and (slug!='classic-ixiquarks' or path==local) and any(x['codec_type']=='audio' for x in meta['streams'])
                return path,duration(meta),path,[(0.,duration(meta))] if audio else []
        except (ValueError,KeyError,StopIteration,sp.CalledProcessError):pass
        return None
    # Explicitly re-recorded short clips take precedence over older demos.
    short=short_history_demo(root,slug)
    if short:return short
    candidates=sorted((root/slug).glob('*/*-demo-hybrid.mp4'),key=lambda p:p.stat().st_mtime,reverse=True)
    picture_only=None
    for path in candidates:
        if not narrated(path) and not (slug=='txalaparta' and landscape_layout(path)==INSTRUMENT_LAYOUT):continue
        if slug=='txalaparta' and not is_mobile_txalaparta(path.parent/'diagnostics'):continue
        try:
            meta=probe(path);v=next(s for s in meta['streams'] if s['codec_type']=='video')
            seconds=duration(meta)
            if (v['width'],v['height'])!=(1920,1080) or seconds<=24:continue
            # The known pre-narration clean stem or retained raw capture,
            # always from this very same recording. No voice in either.
            for stem in (path.parent/'diagnostics/app-audio.m4a',path.parent/'capture.mkv',path.parent/'diagnostics/partial-capture.mkv'):
                if not stem.is_file():continue
                try:
                    clean=probe(stem)
                    a=next(x for x in clean['streams'] if x['codec_type']=='audio')
                    if a.get('channels')==2 and abs(duration(clean)-seconds)<.2 and audible_interior(stem,seconds):
                        return path,seconds,stem,[(0.,seconds)]
                except (ValueError,KeyError,StopIteration,OSError,sp.CalledProcessError):pass
            # A caption gap is NOT proof that the encoded mixed audio is free
            # of narration. Look for an older complete same-run picture/stem
            # pair first; only keep the newest visual as an explicit fallback.
            if picture_only is None:picture_only=(path,seconds,None,[])
        except (ValueError,KeyError,StopIteration,sp.CalledProcessError):continue
    return picture_only


def slicer_motion_start(path):
    """Prefer the genuine grey/white-node gesture in the modern Slicer demo."""
    path=Path(path)
    captions=path.with_name(path.name.removesuffix('-hybrid.mp4')+'-en.srt')
    try:cues=read_srt(captions)
    except (OSError,ValueError):return None
    for phrase in ('grey node','gray node','white control node'):
        for a,b,text in cues:
            if phrase in text.lower():return max(0.,a-.22)
    return None

def fishtank_listening_window(path):
    """Prefer the uninterrupted proximity-resonance scene, before Share."""
    path=Path(path)
    captions=path.with_name(path.name.removesuffix('-hybrid.mp4')+'-en.srt')
    try:cues=read_srt(captions)
    except (OSError,ValueError):return None
    for i,(a,b,text) in enumerate(cues[:-1]):
        if 'resonances when they pass close' in text.lower():
            return a,cues[i+1][0]-.35
    return None

def plan_cuts(cues,length,available):
    """Use long, unique real shots, keeping the first line and final URL."""
    credit=cues[2] if len(cues)==22 else None
    bounds=credit_bounds(cues)
    cues=chapter_cues(cues)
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
            active=intervals
            if intervals and audio_source and Path(audio_source).is_file():
                try:active=audio_activity(audio_source)
                except (OSError,ValueError,sp.CalledProcessError):pass
            offset=closest_offset(offset,seconds,clip,active,left,seconds-right-clip)
            if slug=='slicer':
                gesture=slicer_motion_start(path)
                if gesture is not None:offset=max(left,min(seconds-right-clip,gesture))
            if slug=='fishtank':
                window=fishtank_listening_window(path)
                if window:
                    lo_source=max(left,window[0])
                    hi_source=min(seconds-right,window[1])-clip
                    if hi_source>=lo_source:
                        offset=closest_offset(lo_source,seconds,clip,active,lo_source,hi_source)
            cuts.append(dict(scene=number,app=slug,start_frame=lo,end_frame=hi,source=str(path),
                             source_start=round(offset,3),view=mode,audio_source=str(audio_source) if audio_source is not None else None,audio_intervals=intervals))
            used.add(str(path))
    opening_start=cues[0][1]+.15
    if 'site-ixi-home' in available:
        # Cover the full opening sentence and at least the reported 0–2s banner.
        opening_start=max(3.2,opening_start)
        add(1,INTRO_SITE,0.,opening_start,1.,20.)
    # Reserve the added spoken credit for the actual residency archive/card,
    # rather than painting unrelated early-app footage over it. Keep the
    # established chapter numbering and extend the absolute opening limit.
    extra=(credit[1]-credit[0]+.6) if credit else 0.
    opening_end=min(30.+extra,cues[3][0]-.5,length-6)
    if credit:
        lo,hi=bounds
        add(1,OPENING,opening_start,min(opening_end,lo/FPS),5.,8.)
        # The real, moving DRU page replaces the entire previous card, even
        # when this is an already-expanded 22-cue master from an earlier edit.
        add(2,[('site-dru',0.,'full')],lo/FPS,hi/FPS,1.,30.)
        add(1,OPENING,max(opening_start,hi/FPS),opening_end,5.,8.)
    else:
        add(1,OPENING,opening_start,opening_end,5.,8.)
    # Old website masters still contain the original chapter ordering.
    # Their pictures may be refreshed but their speech cannot be moved or
    # re-pronounced without regenerating the narrated master.
    plan=PLAN
    if cues[14][2].startswith('Rebuilt in C++/JUCE'):
        plan={k:v for k,v in PLAN.items() if k<15}
        plan.update({15:[('stocksynth',.42,'full'),('lauki',.32,'full')],
                     16:[('slicer',.36,'full'),('spindrum',.57,'full')],
                     17:PLAN[16],18:PLAN[17]})
    for number,shots in plan.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        end=min(round((next_start-CHAPTER_LEAD)*FPS)/FPS,length-6)
        start=max(0.,round((a-CHAPTER_LEAD)*FPS)/FPS)
        # Match the book cover to the latter half of the spoken sentence,
        # when the actual title is mentioned, not to the subsequent chapter.
        if number==12:
            split=a+.56*(b-a)
            add(number,[shots[0]],start,split,2.,7.)
            add(number,[shots[1]],max(start,split),min(end,b+.85),2.5,9.)
            continue
        if number==13:
            # Keep Thor's research homepage alongside the research chapter,
            # rather than displacing the supplied Threnoscope illustration.
            add(number,shots,start,min(end,b+.65),3.,8.)
            continue
        if shots and shots[0][0]=='txalaparta':
            # First clause is ixi lang, already shown in chapter 8. Leave
            # the real website visible there; other experiments follow.
            start=max(start,a+.5*(b-a))
            end=min(round((next_start-CHAPTER_LEAD)*FPS)/FPS,length-6)
        add(number,shots,start,end,5.,11.)
    for number,shots in GAP_PLAN.items():
        a,b,_=cues[number-1];next_start=cues[number][0]
        add(number,shots,b+.15,min(next_start-.35,length-6),5.,11.)
    # The original documentary's closing question and website URL are never
    # replaced by an application outro or secondary narrator.
    closing=round(cues[19][0]*FPS)
    return sorted((c for c in cuts if c['end_frame']<=closing),key=lambda c:c['start_frame'])

def web_gaps(cuts,frames):
    """Unoccupied spans on the original timeline."""
    cursor=0
    for cut in cuts:
        if cut['start_frame']>cursor:yield cursor,cut['start_frame']
        cursor=cut['end_frame']
    if cursor<frames:yield cursor,frames


def stabilize_website_gaps(cuts,available):
    """Never flash the web for a fraction of a second between real shots.

    Extend neighboring genuine clips, retaining their matched audio offsets.
    If no source has enough headroom, make the website a readable hold by
    trimming an edge instead. Do not remove any of the narration.
    """
    cuts=[dict(c) for c in cuts]
    def bounds(c):
        seconds=available[c['app']][1]
        left,right=(.7,.7) if c['app'].startswith(('classic-','site-')) else (8.,7.)
        return left,seconds-right
    def size(c):return c['end_frame']-c['start_frame']
    def room(c):
        left,right=bounds(c)
        return max(0,math.floor((right-left)*FPS+1e-6)-size(c))
    def grow(c,amount,at_start=False):
        if not amount:return
        offset=c['source_start']
        if at_start:
            c['start_frame']-=amount;offset-=amount/FPS
        else:c['end_frame']+=amount
        left,right=bounds(c)
        c['source_start']=round(max(left,min(offset,right-size(c)/FPS)),3)
    i=0
    while i+1<len(cuts):
        a,b=cuts[i:i+2]
        gap=b['start_frame']-a['end_frame']
        if not 0<gap<MIN_WEBSITE_FRAMES:
            i+=1;continue
        if room(a)+room(b)>=gap:
            # Prefer the outgoing moving instrument; do not extend a static
            # web image if the incoming app can absorb the entire gap.
            if a['app'].startswith('site-') and not b['app'].startswith('site-'):
                before=min(gap,room(b));after=gap-before
            else:
                after=min(gap,room(a));before=gap-after
            grow(a,after);grow(b,before,True)
            i+=1;continue
        # Both genuine source clips are nearly exhausted. Give the website a
        # proper hold rather than inventing additional moving app footage.
        need=MIN_WEBSITE_FRAMES-gap
        trim_a=min(need,max(0,size(a)-3*FPS));need-=trim_a
        trim_b=min(need,max(0,size(b)-3*FPS));need-=trim_b
        if not need:
            a['end_frame']-=trim_a
            b['start_frame']+=trim_b
            b['source_start']=round(b['source_start']+trim_b/FPS,3)
            i+=1;continue
        # Very rare: two tiny, exhausted sources. Keep the more substantial
        # shot (and always keep the opening homepage) instead of flashing.
        drop=i+1 if a['app']=='site-ixi-home' or size(a)>=size(b) else i
        print(f"History pacing: omitted exhausted short {cuts[drop]['app']} shot.",flush=True)
        cuts.pop(drop);i=max(0,i-1)
    return cuts


def protect_website_holds(removed,cuts,frames):
    """Keep meaningful web shots, not silence at their boundaries.

    Entirely voice-free gaps between app shots can disappear. If silence is
    at the edge of a narrated website shot, trim from that edge. Only an
    internal edit needs readable source footage on *both* sides. All proposed
    deletions must already be safely outside the narrated intervals.
    """
    result=[]
    for lo,hi in web_gaps(cuts,frames):
        cursor=lo
        for a,b in removed:
            if a>=hi or b<=lo:continue
            a=max(a,lo);b=min(b,hi)
            if a==lo and b==hi:
                # No voice on this website at all: cut directly from one
                # instrument to the next, rather than save two silent scraps.
                result.append((lo,hi));break
            if a!=lo:a=max(a,cursor+MIN_WEBSITE_FRAMES)
            if b!=hi:b=min(b,hi-MIN_WEBSITE_FRAMES)
            if b-a<round(.5*FPS):continue
            result.append((a,b));cursor=b
    return result


def website_pauses(cues,cuts,frames):
    """Compact the silent website, protecting speech and the final URL.

    Use the original voice-aligned SRT, not the scene durations. There is
    no soundtrack to justify lingering on a website once a sentence ends.
    """
    safe=[]
    for (_,end,_),(start,_,_) in zip(cues,cues[1:]):
        lo=math.ceil((end+SPEECH_TAIL)*FPS)
        hi=min(round((start-CHAPTER_LEAD)*FPS),frames-6*FPS)
        if hi>lo:safe.append((lo,hi))
    return protect_website_holds(safe,cuts,frames)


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
    prefix=('[1:a:0][2:a:0]amix=inputs=2:duration=first:normalize=0,volume=1.5dB,alimiter=limit=0.76:level=0:latency=1,' if mix else '[1:a:0]')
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

def end_card_png(folder):
    """Original pixel logo on white, plain black URL, no outline or shadow."""
    import base64
    from .vertical import LOGO_GIF
    folder=Path(folder)
    logo=folder/'ixi-end-logo.gif';logo.write_bytes(base64.b64decode(LOGO_GIF,validate=True))
    card=folder/'ixi-end-card.png'
    ff('-f','lavfi','-i','color=white:s=1920x1080:r=30','-i',logo,
       '-filter_complex_threads','1','-filter_complex',
       "[1:v]format=rgba,scale=352:224:flags=neighbor[logo];"
       "[0:v][logo]overlay=(W-w)/2:345,drawtext=text='"+END_URL+
       "':font='DejaVu Sans':fontsize=48:fontcolor=black:x=(w-tw)/2:y=640[v]",
       '-map','[v]','-frames:v',1,'-threads','1',card)
    return card


def montage(source,dest,cues,root,report,strict_audio=False):
    source=Path(source).resolve();dest=Path(dest).resolve();root=Path(root).resolve()
    if source==dest or dest.exists():raise ValueError('Refusing to overwrite montage footage.')
    meta=probe(source);v=next(s for s in meta['streams'] if s['codec_type']=='video')
    if (v['width'],v['height'])!=(1920,1080):raise ValueError('Expected full-height 1080p documentary.')
    length=duration(meta);frames=round(float(v.get('duration',length))*FPS)
    if v.get('r_frame_rate')=='30/1' and str(v.get('nb_frames','')).isdigit():frames=int(v['nb_frames'])
    slugs={s[0] for entries in [INTRO_SITE,OPENING,*PLAN.values(),*GAP_PLAN.values()] for s in entries}
    if len(cues)==22:slugs.add('site-dru')
    available={s:x for s in slugs if (x:=latest_demo(root,s))}
    if len(cues)==22 and 'site-dru' not in available:
        raise ValueError('The DRU residency navigation could not be captured. Check https://www.druh.co.uk/current.html and retry --montage; the old card will not be used.')
    if strict_audio:
        missing=sorted(s for s in slugs if not s.startswith(('classic-','site-'))
                       and (s not in available or not available[s][3]))
        if missing:
            raise ValueError('Missing clean instrument audio: '+', '.join(missing)+
                             '. Run ./record-demo.sh ixi-history --refresh-audio before montage.')
    cuts=stabilize_website_gaps(plan_cuts(cues,length,available),available)
    if len(cues)==22:
        lo,hi=credit_bounds(cues)
        if not any(c['app']=='site-dru' and c['start_frame']<=lo and c['end_frame']>=hi for c in cuts):
            raise ValueError('DRU navigation does not cover the full previous card; refusing to show that card.')
    if not cuts:raise ValueError('No matching clean horizontal app recordings found in '+str(root))
    # Replace the whole final spoken URL scene and at least five seconds
    # of the old website with a clean ixi logo card (even without homepage cache).
    closing_start=max(0,min(frames-5*FPS,round(cues[-1][0]*FPS)))
    removed=website_pauses(cues,cuts,frames)
    keep=keep_ranges(frames,removed)
    expected_frames=sum(b-a for a,b in keep)
    retime_cues(cues,removed)  # verify no narration is removed before rendering
    with tempfile.TemporaryDirectory(prefix='ixi-history-montage-',dir=dest.parent) as tmp:
        tmp=Path(tmp);segments=[];cursor=0
        card=end_card_png(tmp)
        def segment(path,offset,count,view,scene=0,app=None,closing_url=False,website_hold=False):
            if count<=0:return
            f=tmp/f'{len(segments):03}.mp4'
            # After seeking, timestamp rounding can leave the tail one frame
            # short. Extend by at most two frames, capped by -frames:v below.
            # A genuinely truncated/short source still fails the count check.
            filt='fps=30,setsar=1,tpad=stop_mode=clone:stop=2'
            if website_hold:
                # A short readable view of a genuine captured page should not
                # contain an internal navigation/scroll flash. Hold a real
                # frame from the middle, never freeze an actual instrument.
                offset+=(count//2)/FPS
                filt=f'trim=end_frame=1,setsar=1,tpad=stop_mode=clone:stop={count},fps=30'
            # Never render an Instagram/Shorts deliverable in the documentary.
            if Path(path).name.endswith('-vertical.mp4'):
                raise ValueError('Social videos are not history sources. Capture APP --history-clip instead.')
            # Dedicated original full window or verified mobile viewport.
            if Path(path).name=='history-source.mkv':
                filt='scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x1b2026,'+filt
                view='full'
            if view=='detail':
                # A closer center crop of the phone recording and stronger
                # detail zoom for the unusually wide moving fields.
                cw,ch=(960,540) if app=='txalaparta' else (1280,720) if app=='clinamen' else (1440,810)
                filt=f'crop={cw}:{ch}:(iw-ow)/2:(ih-oh)/2,scale=1920:1080:flags=lanczos,'+filt
            if app and app.startswith('classic-'):
                names={'crystals':'SoundCrystals','funboxes':'FunBoxes','micworld':'micWorld','stocksynth':'StockSynth','spindrum':'SpinDrum','grainbox':'grainBox','ixiquarks':'ixiQuarks'}
                slug=app[8:]
                label=names.get(slug,slug.capitalize())+(' - original software' if slug=='ixiquarks' and Path(path).name==LIVE_IXIQUARKS_CACHE else ' - archival video' if slug=='ixiquarks' else ' - classic version')
                filt+=f",drawtext=text='{label}':fontcolor=white:fontsize=28:box=1:boxcolor=black@0.60:boxborderw=9:x=32:y=32"
            inputs=['-loop','1','-framerate',str(FPS),'-i',card] if closing_url else ['-ss',f'{offset:.6f}','-i',path]
            if closing_url:filt='fps=30,setsar=1'
            ff(*inputs,'-map','0:v:0','-an','-vf',filt,
               '-frames:v',count,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
               '-pix_fmt','yuv420p','-video_track_timescale','90000',f)
            actual=int(next(s for s in probe(f)['streams'] if s['codec_type']=='video')['nb_frames'])
            if actual!=count:raise RuntimeError(f'Montage shot has {actual} frames, expected {count}: {path}')
            segments.append((f,count))
        def website_segment(lo,hi):
            for a,b in keep:
                start=max(a,lo);end=min(b,hi)
                if end<=start:continue
                if end>closing_start:
                    if start<closing_start:segment(source,start/FPS,closing_start-start,'full')
                    tail=max(start,closing_start)
                    segment(card,0,end-tail,'full',closing_url=True)
                else:segment(source,start/FPS,end-start,'full',website_hold=(end-start<=5*FPS and start>0))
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
        for c in cuts:
            if (not c['app'].startswith(('classic-','site-')) and c['app_audio_status']=='mixed'
                    and c.get('app_audio_rms_dbfs',-100)<-42):
                c['app_audio_status']='inaudibly-quiet-excerpt'
        missing_audio=[c for c in cuts if not c['app'].startswith('site-') and (c['app']!='classic-ixiquarks' or Path(c['source']).name==LIVE_IXIQUARKS_CACHE)
                       and c['app_audio_status']!='mixed']
        for c in missing_audio:
            print(f"History audio: {c['app']} has no usable audible cutaway ({c['app_audio_status']}).",flush=True)
        refresh=[c['app'] for c in missing_audio if not c['app'].startswith('classic-')]
        if refresh:
            print('Record these demos again for a clean app track: '+', '.join(refresh),flush=True)
            if strict_audio:raise ValueError('An instrument cut is silent: '+', '.join(refresh)+'. Record it with APP --history-clip, then retry montage.')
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
    web_shots=[]
    for lo,hi in web_gaps(cuts,frames):
        for a,b in keep:
            x,y=max(a,lo),min(b,hi,closing_start)
            if y<=x:continue
            speech=sum(max(0.,min(y/FPS,end)-max(x/FPS,start)) for start,end,_ in cues)
            web_shots.append({'start_frame':round(timeline_time(x/FPS,removed)*FPS),
                              'end_frame':round(timeline_time(y/FPS,removed)*FPS),
                              'original_start_frame':x,'original_end_frame':y,
                              'spoken_seconds':round(speech,3),
                              'unspoken_seconds':round(max(0.,(y-x)/FPS-speech),3)})
    cuts=[output_cut(c,removed) for c in cuts]
    Path(report).write_text(json.dumps({'source':str(source),'cuts':cuts,
        'removed_pauses':removed,'website_shots':web_shots,'minimum_website_hold_seconds':MIN_WEBSITE_FRAMES/FPS,'original_duration':length,'output_duration':expected_frames/FPS,
        'seconds_of_cutaways':sum((x['end_frame']-x['start_frame'])/FPS for x in cuts),
        'seconds_of_app_audio':round(audio_seconds,2),
        'apps_without_audible_audio':[{'app':c['app'],'reason':c['app_audio_status']} for c in missing_audio],
        'closing_card':'original ixi logo / plain black URL on white',
        'closing_card_start':timeline_time(closing_start/FPS,removed),
        'closing_url_repositioned':True,
        'missing_apps':sorted(slugs-set(available))},indent=2)+'\n')
    return cuts

def demos_root():
    return Path(os.environ.get('IXI_HISTORY_DEMOS_ROOT',str(ROOT/'outputs'))).expanduser().resolve()

def history_audio_status(root=None):
    """Report which modern demos need a new clean recording, without rendering."""
    root=demos_root() if root is None else Path(root)
    apps=sorted({app for entries in PLAN.values() for app,_,_ in entries
                 if not app.startswith(('classic-','site-'))})
    missing=[]
    for app in apps:
        item=latest_demo(root,app)
        if item and item[2] is not None and item[3]:
            print(f'{app}: clean stereo audio available ({item[2]})')
        else:
            missing.append(app)
            print(f'{app}: '+('no completed demo' if item is None else 'no audible clean app track'))
    if missing:
        print('Re-record only the missing demos:')
        for app in missing:print(f'  ./record-demo.sh {app} --history-clip')
    else:print('All modern demos have a clean app track.')
    return missing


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
    # A previous master has the ambient music inseparably mixed with the
    # voice and may contain a desktop browser shot. Never reuse that audio.
    require_music_free_master(old/'diagnostics')
    srt=original_tracks(old)
    if not all(p.is_file() for p in srt) or not (old/'YouTube.txt').is_file():raise ValueError('Original metadata or subtitles are missing.')
    cues=read_srt(srt[0])
    if chapter_cues(cues)[14][2].startswith('Rebuilt in C++/JUCE'):
        print('This older master still has the old pronunciation and spoken order. Run ./record-demo.sh ixi-history once for the revised narration and closing sequence.',flush=True)
    dest=base/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-montage')
    dest.mkdir(parents=True,exist_ok=False)
    diag=dest/'diagnostics';diag.mkdir()
    video=dest/HISTORY_VIDEO
    try:
        # Keep a reusable original alongside every new edit, including when
        # the user moves or renames the output folder.
        from .history_revision import revise_history_master
        from .history_bausola import insert_credit, update_metadata
        revised_source,revised_tracks=revise_history_master(source,srt,diag)
        expanded,expanded_tracks=insert_credit(revised_source,revised_tracks,diag)
        master=save_website_base(expanded,diag)
        # The independently retained master owns the exact data. Never delete
        # the user's source, only temporary revisions created in this run.
        for temporary in {revised_source,expanded}-{source}:
            temporary.unlink()
        revised_tracks=expanded_tracks
        saved=preserve_tracks(revised_tracks,diag)
        cues=read_srt(saved[0])
        from .history_classics import ensure_classics
        ensure_classics(demos_root())
        if len(cues)==22:
            from .history_dru import ensure_dru
            ensure_dru(demos_root()/CLASSIC_CACHE)
        cuts=montage(master,video,cues,demos_root(),diag/'history-montage.json',strict_audio=True)
        removed=json.loads((diag/'history-montage.json').read_text())['removed_pauses']
        write_montage_tracks(saved,dest,removed)
        for p in [old/'diagnostics/landscape-layout.json',old/'diagnostics'/POLICY_FILE]:
            shutil.copyfile(p,diag/p.name)
        (dest/'YouTube.txt').write_text(update_metadata((old/'YouTube.txt').read_text(encoding='utf-8')),encoding='utf-8')
        ff('-ss',f'{cuts[len(cuts)//2]["start_frame"]/FPS+0.5:.3f}','-i',video,'-frames:v','1',dest/'thumbnail-preview.jpg')
    except Exception:
        shutil.rmtree(dest)
        raise
    print('History montage:',video,flush=True)
    return video
