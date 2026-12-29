"""Local preparation of genuine, picture-only historical documentary assets.

The user's ixiQuarks demos are linked from the original ixi video archive.
Only video-only representations from the owner's uploads are requested;
there is no muxed/audio fallback. The book image is the real published cover.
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


def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*map(str,args)],check=True)


def probe(path):
    return json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))


def active_window(path,minimum=12.,region=None):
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
    start=max(range(len(scores)-n+1),key=score)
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


def record_ixiquarks(dest):
    local=os.environ.get('IXI_HISTORY_IXIQUARKS_VIDEO')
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
