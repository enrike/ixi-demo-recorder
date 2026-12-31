"""Replace only revised documentary sentences in a music-free narrated master."""
from pathlib import Path
import json
import tempfile

from .captions import media_duration, read_srt, stamp
from .history_bausola import chapter_cues
from .narration import make_narration, standard_synth, ffmpeg, video_hash, probe

OLD_WORDS = {
    5: "Workshops, installations and concerts connected software development with artistic practice.",
    8: "The Backyard and the ixi netlabel extended the project to code, learning and music releases.",
}


PRONUNCIATION_FILE='history-pronunciation.json'
PRONUNCIATION={'txalaparta':'chalaparta'}

def mark_history_pronunciation(diagnostic):
    (Path(diagnostic)/PRONUNCIATION_FILE).write_text(json.dumps(PRONUNCIATION)+'\n')

def current_history_pronunciation(diagnostic):
    try:return json.loads((Path(diagnostic)/PRONUNCIATION_FILE).read_text())==PRONUNCIATION
    except (OSError,ValueError):return False


def revise_history_master(source, tracks, diagnostic, synth=None):
    """Reuse the actual website pictures and all unchanged speech. Never edit input files.

    Caller must verify that the original soundtrack is narration-only.
    The separate replacements are bounded by the next original spoken cue.
    """
    from apps.ixi_history import C06, C09, C10, TRANSLATIONS
    diagnostic = Path(diagnostic)
    tracks = list(map(Path, tracks))
    cues = [read_srt(path) for path in tracks]
    if len(cues) != 4 or any(len(c) != len(cues[0]) for c in cues):
        raise ValueError('Expected four matching history tracks.')
    chapter_cues(cues[0])
    shift=len(cues[0])-21
    workshop,backyard,txalaparta=(5+shift,8+shift,9+shift)
    if any([x[:2] for x in c] != [x[:2] for x in cues[0]] for c in cues[1:]):
        raise ValueError('History language track timings disagree.')
    new_words = {workshop:C06, backyard:C09, txalaparta:C10}
    changed = [i+shift for i, old in OLD_WORDS.items() if cues[0][i+shift][2] == old]
    source_diag=Path(source).parent
    if source_diag.name!='diagnostics':source_diag=source_diag/'diagnostics'
    pronounced=current_history_pronunciation(source_diag)
    if cues[0][txalaparta][2]==C10 and not pronounced:changed.append(txalaparta)
    diagnostic.mkdir(parents=True, exist_ok=True)
    if not changed:
        if pronounced:mark_history_pronunciation(diagnostic)
        return Path(source), tracks
    if synth is None:
        synth, _ = standard_synth('en')
    seconds = media_duration(source)
    slots = []
    mute = []
    for i in changed:
        a, b, _ = cues[0][i]
        # make_narration places speech 120 ms after the cue start.
        slots.append([a-.12, cues[0][i+1][0]-.40, new_words[i]])
        mute.append((max(cues[0][i-1][1]+.05,a-.15), min(cues[0][i+1][0]-.05,b+.18)))
    diagnostic.mkdir(parents=True, exist_ok=True)
    final = diagnostic/'history-revised-master.mp4'
    if final.exists():
        raise ValueError('Refusing to overwrite an existing revised master.')
    with tempfile.TemporaryDirectory(prefix='.history-voice-',dir=diagnostic) as tmp:
        tmp=Path(tmp);stem=tmp/'voice.wav';candidate=tmp/'master.mp4'
        try:
            events=make_narration(slots,seconds,synth,stem,max_speed=1.35)
        except ValueError as exc:
            raise ValueError('The revised sentences do not fit the old recording. Record one new history master with ./record-demo.sh ixi-history. '+str(exc)) from exc
        expr='+'.join(f'between(t,{a:.6f},{b:.6f})' for a,b in mute)
        filt=(f"[0:a]volume='if(gt({expr},0),0,1)':eval=frame[old];"
              "[1:a]pan=stereo|c0=c0|c1=c0[new];"
              "[old][new]amix=inputs=2:duration=first:normalize=0,"
              "alimiter=limit=0.76:level=0:latency=1[a]")
        ffmpeg('-y','-i',source,'-i',stem,'-filter_complex',filt,'-map','0:v:0','-map','[a]',
               '-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',candidate)
        if video_hash(candidate)!=video_hash(source) or abs(media_duration(candidate)-seconds)>.2:
            raise RuntimeError('Revised narration changed the original video.')
        if next(x for x in probe(candidate)['streams'] if x['codec_type']=='audio')['channels']!=2:
            raise RuntimeError('Revised narration is not stereo.')
        for i,event in zip(changed,events):
            # Pronunciation-only change must retain the original written text.
            translations=[cue[i][2] for cue in cues] if i==txalaparta else [new_words[i],*TRANSLATIONS[new_words[i]]]
            for cue,text in zip(cues,translations):
                cue[i]=[event['start'],event['end'],text]
        # All language tracks share the same new exact audio timings.
        revised=[]
        for lang,cue in zip(('en','es','is','eu'),cues):
            path=diagnostic/f'history-revised-{lang}.srt'
            path.write_text('\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n'
                                       for i,(a,b,text) in enumerate(cue,1)),encoding='utf-8')
            revised.append(path)
        candidate.replace(final)
    (diagnostic/'history-narration-revision.json').write_text(json.dumps({
        'source':str(source),'revised_scenes':[i+1 for i in changed],
        'events':events},indent=2)+'\n')
    if pronounced or txalaparta in changed:mark_history_pronunciation(diagnostic)
    print('Updated only revised narration scenes '+', '.join(str(i+1) for i in changed)+'; original pictures retained.',flush=True)
    return final,revised
