"""Assemble an existing local stereo soundtrack for the silent website film."""
from array import array
import json
import math
from pathlib import Path
import sys
import tempfile
import wave

from .audio import measure_loudness
from .captions import media_duration
from .util import run

RATE=48000
BLOCK=.25
OVERLAP=1.5


def db(power):
    return 10*math.log10(max(power,1e-12))


def choose_outro_offset(path,length,cycle):
    """Scan an entire repeat for a resonant end, not just the first 24s.

    Analyze actual stereo PCM energy in 250 ms blocks. Prefer offset zero
    or the earliest satisfactory end, preserving the soundtrack's sparsity.
    Require evidence of sound both before the fade and near the end.
    """
    with wave.open(str(path),'rb') as wav:
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth())!=(RATE,2,2):
            raise ValueError('Expected 48 kHz stereo PCM soundtrack.')
        power=[0.]
        while True:
            data=wav.readframes(round(BLOCK*RATE))
            if not data:break
            samples=array('h');samples.frombytes(data)
            if sys.byteorder!='little':samples.byteswap()
            power.append(power[-1]+sum(v*v for v in samples)/(len(samples)*32768**2))
    blocks=len(power)-1
    def level(a,b):
        a=max(0,min(blocks,round(a/BLOCK)));b=max(a,min(blocks,round(b/BLOCK)))
        return db((power[b]-power[a])/max(1,b-a))
    best=None
    for i in range(math.floor(min(cycle,blocks*BLOCK-length)/BLOCK)+1):
        shift=i*BLOCK;end=length+shift
        before=level(end-8,end-2)
        tail=level(end-2,end)
        # Conservatively above the recorder's -57 dBFS silence threshold.
        if before>=-50 and tail>=-53:
            return shift,before,tail
        score=min(before+50,tail+53)
        if best is None or score>best[0]:best=(score,shift,before,tail)
    if best is not None and best[2]>=-54 and best[3]>=-55:
        return best[1:]
    raise RuntimeError('No audible documentary ending in the full soundtrack cycle. Record a new FishTank ambient soundtrack or select another local recording.')


def attach_history_soundtrack(raw,soundtrack,destination,diagnostic):
    """Copy the captured picture and lay in local sound, with crossfaded loops."""
    raw=Path(raw).resolve();soundtrack=Path(soundtrack).resolve()
    destination=Path(destination).resolve();diagnostic=Path(diagnostic)
    if destination==raw or destination.exists():raise ValueError('Refusing to overwrite soundtrack input or capture.')
    # A previous narrated demo used as the soundtrack would replay its
    # voice in the middle of the documentary. Only use its clean audio stem.
    if soundtrack.stem.endswith('-demo-hybrid'):
        clean=soundtrack.parent/'diagnostics/app-audio.m4a'
        if not clean.is_file():
            raise ValueError('A narrated demo cannot be a history soundtrack without its clean diagnostics/app-audio.m4a. Choose the FishTank ambient WAV instead.')
        soundtrack=clean.resolve()
    length=media_duration(raw);source_length=media_duration(soundtrack)
    if source_length<10:raise RuntimeError('Choose a soundtrack of at least 10 seconds.')
    trim=15 if soundtrack.stem.endswith('-demo-hybrid') and source_length>40 else 0
    end=source_length-2 if trim else source_length
    with tempfile.TemporaryDirectory(prefix='ixi-history-music-') as tmp:
        tmp=Path(tmp);original=tmp/'segment-original.wav';segment=tmp/'segment.wav'
        run('ffmpeg','-hide_banner','-y','-loglevel','error','-ss',str(trim),'-i',soundtrack,
            '-t',str(end-trim),'-map','0:a:0','-vn','-ac','2','-ar',str(RATE),'-c:a','pcm_s16le',original)
        measured=measure_loudness(original)
        loud=measured['integrated_lufs'];peak=measured['true_peak_dbtp']
        if not math.isfinite(loud) or not math.isfinite(peak) or loud < -55:
            raise RuntimeError('The selected soundtrack is silent or too quiet. Record a fresh FishTank ambient soundtrack.')
        # Do not attenuate an already very quiet take. Apply a single gain
        # with ample peak headroom before the recorder's final normalization.
        gain=min(-30-loud,-7-peak,24)
        run('ffmpeg','-hide_banner','-y','-loglevel','error','-i',original,
            '-af',f'volume={gain:.3f}dB','-c:a','pcm_s16le',segment)
        seglen=media_duration(segment);cycle=seglen-OVERLAP
        count=max(1,math.ceil((length+cycle+2-OVERLAP)/cycle))
        looped=segment
        if count>1:
            looped=tmp/'loop.wav';chain=[];last='0:a'
            for i in range(1,count):
                name=f'x{i}'
                chain.append(f'[{last}][{i}:a]acrossfade=d={OVERLAP}:c1=tri:c2=tri[{name}]')
                last=name
            inputs=[arg for _ in range(count) for arg in ('-i',segment)]
            run('ffmpeg','-hide_banner','-y','-loglevel','error',*inputs,'-filter_complex',';'.join(chain),
                '-map',f'[{last}]','-c:a','pcm_s16le',looped)
        if media_duration(looped)<length+cycle:
            raise RuntimeError('Soundtrack is shorter than the required searchable loop.')
        offset,before,tail=choose_outro_offset(looped,length,cycle)
        print(f'Documentary soundtrack: offset {offset:.2f}s; outro {before:.1f} dBFS; final two seconds {tail:.1f} dBFS.',flush=True)
        candidate=tmp/'mux.mkv'
        run('ffmpeg','-hide_banner','-y','-loglevel','error','-i',raw,'-ss',str(offset),'-i',looped,
            '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','pcm_s16le','-shortest',candidate)
        if abs(media_duration(candidate)-length)>.5:
            raise RuntimeError('Soundtrack mux unexpectedly changed recording duration.')
        # Move across file systems safely and never overwrite an existing raw file.
        import shutil
        shutil.move(candidate,destination)
    report={'file':str(soundtrack),'source_duration':source_length,'trim_start':trim,
            'crossfade_seconds':OVERLAP,'repetitions':count,'offset_seconds':offset,
            'segment_gain_db':gain,'outro_dbfs':before,'last_two_seconds_dbfs':tail}
    (diagnostic/'soundtrack.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
