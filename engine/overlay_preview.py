"""Non-destructive proof of a full-height landscape caption layout.

Only consume the old recorder's finished 1920x1080 band-layout hybrid.
The first 854 rows contain the real app and horizontal padding. Restore
their full height, without distorting the app or re-encoding its audio.
"""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile

from .captions import (LANGUAGES, read_srt, write_fixed_english, media_duration,
                       SEPARATED_STYLE, LANDSCAPE_LAYOUT, verify_fixed_captions)
from .util import output, run

# Enlarging 854 rows to 1080 yields 2428 pixels including lateral padding.
# The central 1920 pixels contain a complete app of aspect <= 16:9.
IMAGE_FILTER = ("crop=1920:854:0:0,scale=-2:1080:flags=lanczos,"
                "crop=1920:1080:(iw-ow)/2:0,setsar=1")
OVERLAY_STYLE = ("Style: Default,DejaVu Sans,34,&H00FFFFFF,&H00FFFFFF,&H00000000,"
                 "&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,80,80,116,1")


def write_overlay(cues, folder, separated=False):
    write_fixed_english(cues, folder)
    path = folder / 'fixed-en.ass'
    ass = path.read_text(encoding='utf-8')
    lines = ass.splitlines()
    indexes = [i for i, line in enumerate(lines) if line.startswith('Style: Default,')]
    if len(indexes) != 1:
        raise ValueError('Unexpected original subtitle style.')
    lines[indexes[0]] = SEPARATED_STYLE if separated else OVERLAY_STYLE
    path.write_text('\n'.join(lines)+'\n', encoding='utf-8')


def media_info(path):
    info = json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
    v = next((s for s in info['streams'] if s['codec_type']=='video'),{})
    a = next((s for s in info['streams'] if s['codec_type']=='audio'),{})
    if (v.get('width'),v.get('height')) != (1920,1080) or a.get('channels') != 2:
        raise ValueError('Expected a 1920×1080 stereo landscape demo.')
    return a


def validate_old_layout(source, duration):
    """Refuse to crop a different layout or visibly wider app content.

    Existing hybrid margins are dark #1b2026 (allow YUV conversion and
    encoding variation). Inspect multiple actual frames, including the
    edges which would be removed by the enlargement.
    """
    for t in (duration*.12,duration*.5,duration*.85):
        pixels = subprocess.check_output(
            ['ffmpeg','-v','error','-ss',str(t),'-i',str(source),
             '-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'])
        if len(pixels) != 1920*1080*3:
            raise ValueError('Cannot read original frame for layout check.')
        def dark_fraction(xs, ys):
            count=total=0
            for y in ys:
                for x in xs:
                    i=(y*1920+x)*3
                    r,g,b=pixels[i:i+3]
                    count += abs(r-27)<=14 and abs(g-32)<=14 and abs(b-38)<=14
                    total += 1
            return count/total
        if dark_fraction(range(8,1920,16),range(982,1080,6)) < .99:
            raise ValueError('The source does not have the original empty lower caption area.')
        for xs in (range(4,194,5),range(1726,1920,5)):
            if dark_fraction(xs,range(4,854,7)) < .995:
                raise ValueError('The app appears wider than 16:9; this preview would cut its sides. Record from raw footage instead.')


def audio_hash(path):
    return output('ffmpeg','-v','error','-i',path,'-map','0:a:0','-c:a','copy',
                  '-f','hash','-hash','sha256','-').strip()


SUBTITLE_LANGUAGES = {'en': ('eng', 'English'), 'es': ('spa', 'Castellano'),
                      'is': ('isl', 'Íslenska'), 'eu': ('eus', 'Euskara')}


def selectable_inputs(source, prefix, primary, duration):
    """All four tracks must have identical cue times to the original master."""
    if primary not in LANGUAGES:
        raise ValueError('Unknown primary subtitle language.')
    ordered = [primary] + [lang for lang in LANGUAGES if lang != primary]
    result = []
    timing = None
    for lang in ordered:
        path = source.with_name(prefix+'-'+lang+'.srt')
        cues = read_srt(path)
        times = [tuple(c[:2]) for c in cues]
        if not times or times[-1][1] > duration+.15 or (timing is not None and times != timing):
            raise ValueError('Invalid or mismatched subtitle timing: '+str(path))
        timing = times
        result.append((lang, path))
    return result


def verify_selectable(path, ordered):
    info = json.loads(output('ffprobe','-v','error','-select_streams','s','-show_streams','-of','json',path))
    tracks = info['streams']
    expected = [SUBTITLE_LANGUAGES[lang][0] for lang, _ in ordered]
    if ([s.get('tags',{}).get('language') for s in tracks] != expected or
        any(s.get('codec_name') != 'mov_text' for s in tracks) or
        [s.get('disposition',{}).get('default',0) for s in tracks] != [1,0,0,0]):
        raise RuntimeError('Preview did not contain the expected four selectable subtitle tracks.')


def overlay_preview(source, baked_language='en', selectable=False, separated=False, destination=None):
    if selectable and separated:
        raise ValueError('Choose selectable or separated captions, not both.')
    source=Path(source).expanduser().resolve()
    if not source.is_file() or not source.name.endswith('-demo-hybrid.mp4'):
        raise ValueError('Choose an original *-demo-hybrid.mp4 file from the recorder.')
    prefix=source.stem.removesuffix('-hybrid')
    suffix='-overlay-selectable.mp4' if selectable else ('-overlay-separated.mp4' if separated else '-overlay-preview.mp4')
    final=Path(destination).resolve() if destination is not None else source.with_name(prefix+suffix)
    if final==source:raise ValueError('Refusing to overwrite original video.')
    if (source.parent/'diagnostics'/'landscape-layout.json').is_file():
        raise ValueError('This source already uses the new full-height layout.')
    if final.exists():
        raise ValueError(f'Preview already exists: {final}. Move it aside to render another.')
    duration=media_duration(source)
    media_info(source)
    ordered=selectable_inputs(source,prefix,baked_language,duration) if selectable else []
    if not selectable:
        cues=read_srt(source.with_name(prefix+'-'+baked_language+'.srt'))
        if not cues or cues[-1][1] > duration+.15:
            raise ValueError('The last caption exceeds the source duration.')
    validate_old_layout(source,duration)
    print('Creating a full-height preview from the existing hybrid video; stereo audio copied unchanged.',flush=True)
    with tempfile.TemporaryDirectory(prefix='ixi-overlay-') as tmp:
        folder=Path(tmp)
        if not selectable:write_overlay(cues,folder,separated=separated)
        # Keep temporary output beside the final path, then publish by rename
        # only after the video and copied audio have been validated.
        with tempfile.TemporaryDirectory(prefix='ixi-overlay-output-',dir=source.parent) as stage:
            candidate=Path(stage)/final.name
            inputs=[]; maps=[]; metadata=[]
            for i,(lang,path) in enumerate(ordered):
                code,title=SUBTITLE_LANGUAGES[lang]
                inputs.extend(['-i',path])
                maps.extend(['-map',f'{i+1}:s:0'])
                metadata.extend([f'-metadata:s:s:{i}',f'language={code}',
                                 f'-metadata:s:s:{i}',f'handler_name={title}',
                                 f'-disposition:s:{i}','default' if i==0 else '0'])
            vf='setpts=PTS-STARTPTS,'+IMAGE_FILTER+('' if selectable else ',ass=fixed-en.ass')
            run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',source,*inputs,
                '-map','0:v:0','-map','0:a:0',*maps,'-vf',vf,
                '-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-fps_mode','cfr',
                '-c:a','copy',*(['-c:s','mov_text'] if selectable else []),*metadata,
                '-movflags','+faststart',candidate,cwd=folder)
            if selectable:verify_selectable(candidate,ordered)
            if separated:verify_fixed_captions(candidate,cues,baked_language)
            media_info(candidate)
            if abs(media_duration(candidate)-duration)>.20 or audio_hash(candidate)!=audio_hash(source):
                raise RuntimeError('Preview duration or original audio did not match; original retained.')
            candidate.replace(final)
    print('Preview:',final,flush=True)
    if selectable:print('Four selectable subtitle tracks; no text burned into the video.',flush=True)
    if separated:print('Permanent primary captions above the usual player caption area.',flush=True)
    print('Original video and four SRT files retained.'+(' This preview is not selected by the YouTube uploader.' if destination is None else ''),flush=True)
    return final


def upgrade_layout(source, destination, baked_language='en', thumbnail_caption=None):
    """Prepare a separate upload-ready run from a validated old-band MP4.

    The old video, metadata, SRTs and any upload receipts stay untouched.
    Never copy upload state to the new video. Publish the entire new folder
    only after the video and companion files have passed their checks.
    """
    source=Path(source).resolve()
    destination=Path(destination).resolve()
    if destination.exists():raise ValueError('Output directory already exists: '+str(destination))
    if not source.is_file() or not source.name.endswith('-demo-hybrid.mp4'):
        raise ValueError('Choose a completed original hybrid video.')
    prefix=source.stem.removesuffix('-hybrid')
    duration=media_duration(source)
    ordered=selectable_inputs(source,prefix,baked_language,duration)
    description=source.parent/'YouTube.txt'
    if not description.is_file():raise ValueError('Missing YouTube.txt in original recording.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.ixi-upgrade-',dir=destination.parent) as tmp:
        stage=Path(tmp)/'run';stage.mkdir()
        final=stage/source.name
        overlay_preview(source,baked_language,separated=True,destination=final)
        for _,path in ordered:shutil.copy2(path,stage/path.name)
        shutil.copy2(description,stage/description.name)
        cues=read_srt(source.parent/(prefix+'-en.srt'))
        when=next(((a+b)/2 for a,b,txt in cues if txt==thumbnail_caption),duration*.45)
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(min(when,max(0,duration-.1))),
            '-i',final,'-frames:v','1',stage/'thumbnail-preview.jpg')
        diag=stage/'diagnostics';diag.mkdir()
        (diag/'landscape-layout.json').write_text(json.dumps({
            'layout':LANDSCAPE_LAYOUT,'primary_language':baked_language,
            'converted_from':str(source),'audio_hash':audio_hash(source)},indent=2)+'\n')
        stage.rename(destination)
    print('Converted recording:',destination,flush=True)
    return destination
