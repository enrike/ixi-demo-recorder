"""Re-use the exact finished Txalaparta picture with genuine same-run clean audio."""
from pathlib import Path
from datetime import datetime
import json
import math
import shutil
import subprocess
import tempfile

from .audio import measure_loudness, normalization_plan, verify_normalization
from .captions import LANGUAGES, INSTRUMENT_LAYOUT, NARRATED_LAYOUT, read_srt, stamp
from .narration import probe, video_hash, ffmpeg
from prepare_publication import check_package, latest_run

VIDEO = 'Txalaparta-demo-hybrid.mp4'
PREFIX = 'Txalaparta-demo'


def stream_hash(path):
    return ffmpeg('-i', path, '-map', '0:a:0', '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-').strip()


def clean_track(source, seconds):
    """Use only the pre-voice stem or the complete raw capture from the very same run."""
    for track in (source/'diagnostics/app-audio.m4a', source/'capture.mkv',
                  source/'diagnostics/partial-capture.mkv'):
        if not track.is_file():
            continue
        try:
            media = probe(track)
            audio = next(s for s in media['streams'] if s['codec_type']=='audio')
            if (audio.get('channels')==2
                    and abs(float(media['format']['duration'])-seconds)<.2
                    and abs(float(audio.get('start_time',0)))<.15):
                levels = measure_loudness(track)
                if math.isfinite(levels['integrated_lufs']) and levels['integrated_lufs']>-55:
                    return track
        except (OSError, ValueError, KeyError, StopIteration, RuntimeError, subprocess.SubprocessError):
            continue
    raise ValueError('No matching audible original stereo audio retained. Record Txalaparta again: ./record-demo.sh txalaparta')


def scene_intervals(source, cues, seconds):
    """Restore readable original scene timing when its diagnostic matches every cue."""
    try:
        scenes = json.loads((source/'diagnostics/scene-audio.json').read_text())
        intervals = [(float(s['start']), float(s['end'])) for s in scenes]
        if ([s['caption'] for s in scenes] == [text for _,_,text in cues]
                and all(math.isfinite(a) and math.isfinite(b) and 0<=a<b<=seconds+.1 for a,b in intervals)
                and all(b<=c+.001 for (_,b),(c,_) in zip(intervals,intervals[1:]))
                and all(a<=start+.001 and end<=b+.1 for (a,b),(start,end,_) in zip(intervals,cues))):
            return intervals
    except (OSError, ValueError, TypeError, KeyError):
        pass
    # The original delivery SRTs already match the exact unchanged picture.
    return None


def convert(root, requested='latest'):
    """Make a new, upload-ready run. Never attempt voice separation on mixed audio."""
    base = Path(root)/'txalaparta'
    source = latest_run(root, 'txalaparta') if requested=='latest' else Path(requested).expanduser().resolve()
    if source.is_file() and source.name==VIDEO:
        source=source.parent
    video=source/VIDEO
    if not video.is_file():
        raise ValueError('Choose an original completed landscape Txalaparta render directory or its MP4.')
    _, seconds=check_package(source)
    diag=source/'diagnostics'
    marker=json.loads((diag/'landscape-layout.json').read_text())
    if marker.get('layout')==INSTRUMENT_LAYOUT:
        print('Already instrument-only:', video, flush=True)
        return source
    if marker.get('layout')!=NARRATED_LAYOUT:
        raise ValueError('Expected a full-height narrated Txalaparta render with no baked explanatory captions; record again if unavailable.')
    track=clean_track(source,seconds)
    dest=base/(datetime.now().strftime('%Y%m%d-%H%M%S')+'-no-voice')
    base.mkdir(parents=True,exist_ok=True)
    if dest.exists():
        raise ValueError(f'Output already exists: {dest}')
    with tempfile.TemporaryDirectory(prefix='.no-voice-',dir=base) as tmp:
        stage=Path(tmp)/'run';stage.mkdir()
        diagnostic=stage/'diagnostics';diagnostic.mkdir()
        result=stage/VIDEO
        clean=diagnostic/'app-audio.m4a'
        if track.suffix=='.m4a':
            shutil.copy2(track,clean)
        else:
            fade=f'afade=t=out:st={max(0,seconds-1.5):.3f}:d=1.5'
            filt,report=normalization_plan(track,fade)
            ffmpeg('-y','-i',track,'-map','0:a:0','-af',filt,'-c:a','aac','-b:a','256k',clean)
            verify_normalization(clean,report,diagnostic/'loudness.json')
        ffmpeg('-y','-i',video,'-i',clean,'-map','0:v:0','-map','1:a:0',
               '-c','copy','-movflags','+faststart',result)
        media=probe(result)
        if (abs(float(media['format']['duration'])-seconds)>.2
                or video_hash(result)!=video_hash(video) or stream_hash(result)!=stream_hash(clean)):
            raise RuntimeError('Clean remux failed picture, audio or duration validation.')
        levels=measure_loudness(result)
        if not math.isfinite(levels['integrated_lufs']) or levels['integrated_lufs']<=-55 or levels['true_peak_dbtp']>0:
            raise RuntimeError('Replacement audio is silent or clips.')
        intervals=scene_intervals(source,read_srt(source/(PREFIX+'-en.srt')),seconds)
        for lang in LANGUAGES:
            path=source/f'{PREFIX}-{lang}.srt'
            if intervals is None:
                shutil.copy2(path,stage/path.name)
            else:
                cues=read_srt(path)
                (stage/path.name).write_text('\n'.join(
                    f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n'
                    for i,((a,b),(_,_,text)) in enumerate(zip(intervals,cues),1)),encoding='utf-8')
        shutil.copy2(source/'thumbnail-preview.jpg',stage/'thumbnail-preview.jpg')
        # Preserve the title and description, removing old synthesized-voice credits.
        lines=(source/'YouTube.txt').read_text(encoding='utf-8').splitlines()
        metadata=[line for line in lines if not line.startswith(('Basque narration:', 'Piper:', 'English narration:'))]
        index=next((i for i,line in enumerate(metadata) if line.startswith('Suggested visibility:')),len(metadata))
        metadata.insert(index,'Audio: original instrument sound only; no narration.')
        (stage/'YouTube.txt').write_text('\n'.join(metadata)+'\n',encoding='utf-8')
        for name in ('browser-viewport.json','mobile-capture.json','windowed-capture.json','txalaparta-performance.json'):
            if (diag/name).is_file():
                shutil.copy2(diag/name,diagnostic/name)
        (diagnostic/'landscape-layout.json').write_text(json.dumps({
            'layout':INSTRUMENT_LAYOUT,'primary_language':'eu'},indent=2)+'\n')
        (diagnostic/'no-voice.json').write_text(json.dumps({
            'source':str(video),'audio':str(track),'caption_timing':'original scenes' if intervals else 'existing delivery',
            'levels':levels},indent=2)+'\n')
        check_package(stage)
        stage.rename(dest)
    print('Instrument-only Txalaparta:', dest/VIDEO, flush=True)
    return dest
