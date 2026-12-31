"""Finish a late interrupted music-free history tour using its genuine earlier footage."""
from pathlib import Path
import json
import math
import subprocess as sp
import tempfile

from .captions import media_duration, read_srt
from .history_policy import require_music_free_master
from .history_site import TRANSIENT_NETWORK_ERRORS

FPS=30
COMPLETE_SCENES=19
CLOSING_LENGTHS=(13,10)


def late_network_failure(error):
    return ('in perform' in error and
            any(name in error for name in ('20-platforms','21-link')) and
            any(code in error for code in TRANSIENT_NETWORK_ERRORS))


def partial_cues(diagnostic,prefix,expected):
    """Use exact recorded timings; the interrupted cue may have no valid SRT."""
    diagnostic=Path(diagnostic)
    candidates=[]
    for name in ('partial-cues.json','scene-audio-partial.json'):
        try:
            data=json.loads((diagnostic/name).read_text())
            if name=='scene-audio-partial.json':
                data=[[row['start'],row['end'],row['caption']] for row in data]
            candidates.append(data)
        except (OSError,ValueError,TypeError,KeyError):pass
    try:candidates.append(read_srt(diagnostic/f'{prefix}-en.srt'))
    except (OSError,ValueError):pass
    completed=len(expected)-len(CLOSING_LENGTHS)
    for cues in candidates:
        try:
            keep=[[float(a),float(b),text] for a,b,text in cues[:completed]]
            if len(keep)!=completed or [c[2] for c in keep]!=expected[:completed]:continue
            if any(not (math.isfinite(a) and math.isfinite(b) and 0<=a<b) for a,b,_ in keep):continue
            if abs(keep[0][0])>.01 or any(abs(x[1]-y[0])>.05 for x,y in zip(keep,keep[1:])):continue
            return keep
        except (TypeError,ValueError):pass
    raise ValueError(f'The first {completed} scene timings are missing or incomplete; keep the partial capture and its diagnostics.')


def ff(*args):
    sp.run(['ffmpeg','-hide_banner','-v','error','-y',*map(str,args)],check=True)


def frame_count(path):
    return int(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames',
                                '-show_entries','stream=nb_read_frames','-of','csv=p=0',str(path)]).strip())


def recover_late_history(raw,diagnostic,prefix,expected,error):
    """Retain the first 19 scenes and replace only the interrupted closing.

    Both replacement stills come from the already-recorded genuine website,
    not new internet requests or an invented UI. The source remains intact.
    """
    raw=Path(raw);diagnostic=Path(diagnostic)
    require_music_free_master(diagnostic)
    if len(expected) not in (21,22) or not late_network_failure(error):
        raise ValueError('This partial capture did not fail during the last two history scenes.')
    try:cues=partial_cues(diagnostic,prefix,expected)
    except ValueError:
        from apps.ixi_history import C02B
        if len(expected)!=22 or expected[2]!=C02B:raise
        expected=expected[:2]+expected[3:]
        cues=partial_cues(diagnostic,prefix,expected)
    completed=len(expected)-len(CLOSING_LENGTHS)
    shift=len(expected)-21
    end=cues[-1][1];duration=media_duration(raw)
    if duration<end-1.5:
        raise ValueError('The actual partial video ends before all completed scenes.')
    # The scene clock starts just before FFmpeg captures its first frame.
    # Leave a small guard in the long nineteenth scene so an error page
    # appearing at the next navigation cannot survive the recovered cut.
    guard=min(.65,max(0.,end-cues[-1][0]-6.))
    cutoff_frames=math.floor(min(end-guard,duration)*FPS+1e-6)
    cutoff=cutoff_frames/FPS
    if cutoff<=cues[-1][0]:
        raise ValueError('The actual partial video ends before the last completed scene.')
    cues[-1][1]=cutoff
    # Chapters 14 and 15 contain the genuine website home and software pages.
    # Sample near their ends, well after navigation has settled.
    sources={name: max(cues[index][0]+.5,cues[index][1]-2.)
             for name,index in (('software',14+shift),('home',13+shift))}
    output=diagnostic/'recovered-closing.mkv'
    total_frames=cutoff_frames+sum(CLOSING_LENGTHS)*FPS
    with tempfile.TemporaryDirectory(prefix='.history-recover-',dir=diagnostic) as work:
        work=Path(work)
        for name,offset in sources.items():
            ff('-ss',f'{offset:.6f}','-i',raw,'-map','0:v:0','-frames:v','1',work/f'{name}.png')
        candidate=work/'recovered.mkv'
        chain=(f'[0:v]fps={FPS},trim=end_frame={cutoff_frames},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v0];'
               f'[1:v]fps={FPS},trim=end_frame={CLOSING_LENGTHS[0]*FPS},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v1];'
               f'[2:v]fps={FPS},trim=end_frame={CLOSING_LENGTHS[1]*FPS},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v2];'
               '[v0][v1][v2]concat=n=3:v=1:a=0[v]')
        ff('-i',raw,'-loop','1','-framerate',FPS,'-i',work/'software.png',
           '-loop','1','-framerate',FPS,'-i',work/'home.png',
           '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-filter_complex_threads','1',
           '-filter_complex',chain,'-map','[v]','-map','3:a:0','-t',f'{total_frames/FPS:.6f}',
           '-c:v','libx264','-preset','ultrafast','-crf','17','-threads','3',
           '-pix_fmt','yuv420p','-c:a','pcm_s16le',candidate)
        if frame_count(candidate)!=total_frames:
            raise RuntimeError('Recovered video did not contain every expected frame; original kept.')
        candidate.replace(output)
    start=cutoff
    for seconds,text in zip(CLOSING_LENGTHS,expected[completed:]):
        cues.append([start,start+seconds,text]);start+=seconds
    (diagnostic/'history-recovery.json').write_text(json.dumps(
        {'original':str(raw),'completed_scenes':completed,'cutoff_seconds':cutoff,
         'closing_stills_from_seconds':sources,'closing_lengths':list(CLOSING_LENGTHS)},indent=2)+'\n')
    print(f'Recovered {completed} complete history scenes; closing rebuilt from real earlier frames: {output}',flush=True)
    return output,cues
