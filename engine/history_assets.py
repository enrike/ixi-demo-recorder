"""Local preparation of genuine historical documentary assets.

The user's ixiQuarks demos are linked from the original ixi video archive.
Only video-only representations from the owner's uploads are requested;
there is no muxed/audio fallback. A locally recorded performance may retain its
own clean stereo sound. The book image is the real published cover.
"""
from pathlib import Path
from fractions import Fraction
import importlib.util
import json
import os
import shutil
import subprocess as sp
import sys
import tempfile
from urllib.request import Request, urlopen

IXIQUARKS_ARCHIVE='https://www.ixi-audio.net/content/download/ixiquarks/videos.html'
IXIQUARKS_URLS=(
    'https://www.youtube.com/watch?v=64WjsMP17rE',  # Predators
    'https://www.youtube.com/watch?v=okRTpZpOztk',  # Gridder
)
SONIC_WRITING_PAGE='https://www.bloomsbury.com/uk/sonic-writing-9781501313868/'
# Actual front cover image from a public bookseller listing.
SONIC_WRITING_COVER='https://materiaprima.pt/bd/media/images/thor.png'
ARCHIVES=('ixiquarks','sonic-writing')
LIVE_IXIQUARKS_CACHE='ixiquarks-local-performance-v1.mp4'
LIVE_IXIQUARKS_FOLDER='history-ixiquarks-local'


def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)


def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))


def active_window(path,minimum=12.,region=None,audio_ranges=None):
    """Select a genuinely changing 12–14s window from the actual picture.
    
    Several sampled transitions must show motion; an unmoving screenshot
    or a single title-card cut cannot qualify.
    """
    meta=probe(path)
    v=next(s for s in meta['streams'] if s['codec_type']=='video')
    length=float(v['duration'] if v.get('duration') not in (None,'N/A') else meta['format']['duration'])
    stride=240*180
    # When checking an archival inset, measure motion inside the real picture,
    # not across the intentionally empty matte surrounding it.
    crop=(
        f"crop={region['width']}:{region['height']}:{region['x']}:{region['y']}," if region else ''
    )
    raw=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:v:0','-an',
                         '-vf',crop+'fps=2,scale=240:180:flags=area,format=gray',
                         '-pix_fmt','gray','-f','rawvideo','-threads','1','-'])
    frames=len(raw)//stride
    if length<minimum or frames<round(minimum*2)-1:raise ValueError('Choose an ixiQuarks performance of at least 12 seconds.')
    scores=[]
    previous=raw[:stride]
    for i in range(1,frames):
        current=raw[i*stride:(i+1)*stride]
        difference=sum(abs(a-b)>9 for a,b in zip(current,previous))/stride
        scores.append(difference)
        previous=current
    n=min(28,len(scores))
    def score(i):
        window=scores[i:i+n]
        return (sum(x>.0015 for x in window),sum(min(x,.08) for x in window))
    candidates=range(len(scores)-n+1)
    if audio_ranges is not None:
        def audible(i):
            lo,hi=i/2,(i+n)/2
            return sum(max(0.,min(hi,b)-max(lo,a)) for a,b in audio_ranges)
        candidates=[i for i in candidates if score(i)[0]>=max(6,n//3) and audible(i)>=4.]
        if not candidates:raise ValueError('No sustained moving ixiQuarks passage with audible app sound.')
        start=max(candidates,key=lambda i:(audible(i),*score(i)))
    else:start=max(candidates,key=score)
    if score(start)[0]<max(6,n//3):
        raise ValueError('No sustained moving ixiQuarks performance found in the video.')
    offset=start/2
    seconds=min(n/2,length-offset-.05)
    if seconds<=10:raise ValueError('Moving excerpt is too short.')
    return offset,seconds


def video_only_download(url,folder):
    """Explicit video-only format selection, never an audio/muxed download."""
    if shutil.which('yt-dlp'):command=['yt-dlp']
    elif importlib.util.find_spec('yt_dlp'):command=[sys.executable,'-m','yt_dlp']
    else:raise ValueError('Install yt-dlp in the existing venv or set IXI_HISTORY_IXIQUARKS_VIDEO to your local original.')
    output=folder/'source.%(ext)s'
    sp.run([*command,'--ignore-config','--no-playlist','--no-cache-dir','--no-progress',
            '--socket-timeout','20','--retries','1','--no-part',
            '--format','bestvideo[acodec=none][height<=1080]/bestvideo[acodec=none]',
            '--output',str(output),url],check=True)
    files=list(folder.glob('source.*'))
    if len(files)!=1:raise ValueError('No single video-only representation returned.')
    source=files[0]
    streams=probe(source)['streams']
    if not any(s['codec_type']=='video' for s in streams) or any(s['codec_type']=='audio' for s in streams):
        raise ValueError('Expected a video-only stream; refusing to import any audio.')
    return source


def archive_picture_region(video):
    """Fit the original archive picture on a 1080p matte, never over 2x.

    Respect the source display aspect ratio, including non-square pixels
    in a local historical recording. Round to even sizes for yuv420p.
    """
    w,h=int(video['width']),int(video['height'])
    try:
        sar=Fraction(video.get('sample_aspect_ratio','1:1').replace(':','/'))
        if sar<=0:raise ValueError('invalid pixel aspect ratio')
    except (ValueError,ZeroDivisionError,AttributeError):sar=Fraction(1)
    dw=w*sar
    factor=min(Fraction(2),Fraction(1920)/dw,Fraction(1080,h))
    width,height=max(2,int(dw*factor)//2*2),max(2,int(h*factor)//2*2)
    return dict(width=width,height=height,x=((1920-width)//4)*2,y=((1080-height)//4)*2)


def record_ixiquarks(dest,local_source=None):
    local=local_source or os.environ.get('IXI_HISTORY_IXIQUARKS_VIDEO')
    with tempfile.TemporaryDirectory(prefix='ixi-quarks-') as tmp:
        tmp=Path(tmp)
        candidates=[Path(local).expanduser().resolve()] if local else IXIQUARKS_URLS
        errors=[]
        for i,candidate in enumerate(candidates):
            try:
                work=tmp/str(i);work.mkdir()
                source=candidate if local else video_only_download(candidate,work)
                if not source.is_file():raise ValueError('Local ixiQuarks video not found: '+str(source))
                video=next(s for s in probe(source)['streams'] if s['codec_type']=='video')
                region=archive_picture_region(video)
                offset,seconds=active_window(source)
                # Screen recordings from the early 2000s are often only 240p.
                # Preserve the surviving pixels, rather than filling 1080p.
                filt=(f"scale={region['width']}:{region['height']}:flags=bicubic,"
                      f"pad=1920:1080:{region['x']}:{region['y']}:color=0x202020,setsar=1,fps=30")
                part=dest.with_suffix('.part.mp4')
                try:
                    ff('-ss',f'{offset:.3f}','-i',source,'-t',f'{seconds:.3f}','-map','0:v:0','-an',
                       '-vf',filt,
                       '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
                       '-pix_fmt','yuv420p','-movflags','+faststart',part)
                    # Verify the exported cache itself is still moving and silent.
                    active_window(part,minimum=10.5,region=region)
                    if any(s['codec_type']=='audio' for s in probe(part)['streams']):
                        raise ValueError('Unexpected archive audio.')
                    part.replace(dest)
                finally:part.unlink(missing_ok=True)
                dest.with_suffix('.json').write_text(json.dumps({'source':str(candidate),'archive':IXIQUARKS_ARCHIVE,
                    'source_start':offset,'seconds':seconds,'audio':'none',
                    'source_resolution':[video['width'],video['height']],
                    'picture_region':region,'maximum_upscale':2},indent=2)+'\n')
                print(f"Moving ixiQuarks archive: {video['width']}x{video['height']} -> "
                      f"{region['width']}x{region['height']} on 1080p matte: {dest}",flush=True)
                return
            except (OSError,ValueError,StopIteration,sp.CalledProcessError) as err:
                errors.append(str(err))
        raise RuntimeError('No moving ixiQuarks excerpt could be prepared. '+ '; '.join(errors)+
                           ' Supply a local original using IXI_HISTORY_IXIQUARKS_VIDEO.')


def local_ixiquarks_source(cache):
    explicit=os.environ.get('IXI_HISTORY_IXIQUARKS_VIDEO')
    if explicit:return Path(explicit).expanduser().resolve()
    folder=Path(cache).parent/LIVE_IXIQUARKS_FOLDER
    candidates=[p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in ('.mkv','.mp4','.mov','.webm') and '.part.' not in p.name and '.silent.' not in p.name] if folder.is_dir() else []
    return max(candidates,key=lambda p:p.stat().st_mtime_ns).resolve() if candidates else None


def record_live_ixiquarks(source,dest):
    """Use the owner's own clean local performance, never audio from YouTube."""
    from .history_audio import audio_activity
    source=Path(source).resolve();dest=Path(dest)
    streams=probe(source)['streams']
    video=next(s for s in streams if s['codec_type']=='video')
    audio=next((s for s in streams if s['codec_type']=='audio'),None)
    if audio is None:
        print('Local ixiQuarks clip has no audio stream; importing picture only.',flush=True)
        record_ixiquarks(dest,source)
        return
    if audio.get('channels',0)<2:raise ValueError('Record the local ixiQuarks performance with stereo app sound.')
    ranges=audio_activity(source)
    if not ranges:raise ValueError('Local ixiQuarks audio is silent. Check the SuperCollider output and audio monitor.')
    offset,seconds=active_window(source,audio_ranges=ranges)
    region=archive_picture_region(video)
    filt=(f"scale={region['width']}:{region['height']}:flags=bicubic,"
          f"pad=1920:1080:{region['x']}:{region['y']}:color=0x202020,setsar=1,fps=30")
    part=dest.with_suffix('.part.mp4')
    try:
        ff('-ss',f'{offset:.3f}','-i',source,'-t',f'{seconds:.3f}','-map','0:v:0','-map','0:a:0',
           '-vf',filt,'-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
           '-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-ac','2','-ar','48000','-movflags','+faststart',part)
        active_window(part,minimum=10.5,region=region,audio_ranges=audio_activity(part))
        part.replace(dest)
    finally:part.unlink(missing_ok=True)
    dest.with_suffix('.json').write_text(json.dumps({'source':str(source),'source_start':offset,'seconds':seconds,
        'audio':'local-clean-stereo','source_resolution':[video['width'],video['height']],
        'picture_region':region,'maximum_upscale':2},indent=2)+'\n')
    print(f'Local ixiQuarks performance with synchronized stereo sound: {dest}',flush=True)


def prepare_local_ixiquarks(cache):
    """Refresh only this cache when a new local recording has been provided."""
    cache=Path(cache);source=local_ixiquarks_source(cache);dest=cache/LIVE_IXIQUARKS_CACHE
    if source is None:return dest if dest.is_file() else None
    if not source.is_file():raise ValueError('Local ixiQuarks recording not found: '+str(source))
    cache.mkdir(parents=True,exist_ok=True)
    stamp={'path':str(source),'size':source.stat().st_size,'mtime_ns':source.stat().st_mtime_ns}
    try:
        if dest.is_file() and json.loads(dest.with_suffix('.json').read_text()).get('local_source')==stamp:return dest
    except (OSError,ValueError,TypeError,AttributeError):pass
    record_live_ixiquarks(source,dest)
    report=json.loads(dest.with_suffix('.json').read_text())
    report['local_source']=stamp
    dest.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    return dest


# The exact image provided by the project owner. No web request, redraw or
# generated visuals: preserve the entire original aspect ratio on white.
THRENOSCOPE_IMAGE=Path(__file__).resolve().parents[1]/'assets/history/threnoscope.webp'


def prepare_threnoscope(cache):
    from .history_montage import classic_clip_name
    cache.mkdir(parents=True,exist_ok=True)
    dest=cache/classic_clip_name('threnoscope')
    if dest.is_file():return dest
    part=dest.with_suffix('.part.mp4')
    try:
        ff('-i',THRENOSCOPE_IMAGE,'-t','14','-map','0:v:0','-an',
           '-vf','scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1,tpad=stop_mode=clone:stop_duration=14,fps=30',
           '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',part)
        streams=probe(part)['streams']
        if [(s['codec_type'],s.get('width'),s.get('height')) for s in streams]!=[('video',1920,1080)]:
            raise ValueError('Threnoscope image did not yield a silent 1080p shot.')
        if int(streams[0]['nb_frames'])!=420:raise ValueError('Incorrect Threnoscope still duration.')
        part.replace(dest)
    finally:part.unlink(missing_ok=True)
    print('Owner-provided Threnoscope image:',dest,flush=True)
    return dest


def record_sonic_cover(dest):
    local=os.environ.get('IXI_HISTORY_SONIC_COVER')
    with tempfile.TemporaryDirectory(prefix='ixi-book-cover-') as tmp:
        tmp=Path(tmp)
        source=Path(local).expanduser().resolve() if local else tmp/'cover.png'
        if not local:
            with urlopen(Request(SONIC_WRITING_COVER,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as response:
                data=response.read(12*1024*1024+1)
            if len(data)>12*1024*1024:raise ValueError('Cover image too large.')
            source.write_bytes(data)
        meta=probe(source)
        v=next(s for s in meta['streams'] if s['codec_type']=='video')
        if v['width']<100 or v['height']<150:raise ValueError('Sonic Writing cover image is too small.')
        part=dest.with_suffix('.part.mp4')
        try:
            ff('-loop','1','-framerate','30','-i',source,'-t','16','-map','0:v:0','-an',
               '-vf','scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=white,setsar=1',
               '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',part)
            part.replace(dest)
        finally:part.unlink(missing_ok=True)
        dest.with_suffix('.json').write_text(json.dumps({'source':str(source) if local else SONIC_WRITING_COVER,
            'book':SONIC_WRITING_PAGE,'audio':'none'},indent=2)+'\n')
        print('Sonic Writing book cover:',dest,flush=True)


def prepare_archives(root,slugs):
    from .history_montage import classic_clip_name
    root.mkdir(parents=True,exist_ok=True)
    for slug in slugs:
        if slug not in ARCHIVES:continue
        dest=root/classic_clip_name(slug)
        if dest.is_file():continue
        try:
            (record_ixiquarks if slug=='ixiquarks' else record_sonic_cover)(dest)
        except (OSError,RuntimeError,ValueError,StopIteration,sp.CalledProcessError) as err:
            print(f'History asset {slug} unavailable; no fabricated/static substitute: {err}',flush=True)
