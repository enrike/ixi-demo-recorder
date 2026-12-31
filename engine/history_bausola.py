"""Insert the new early-history credit without recapturing any instrument.

The archive card quotes the collective's own 2002 news archive; it is not
presented as a photo of David or an invented historical photograph.
"""
import json
import math
from pathlib import Path
import tempfile
import wave

from .captions import media_duration, read_srt, stamp
from .narration import RATE, ffmpeg, probe, speech_pcm, speech_text, standard_synth

FPS = 30
ARCHIVE_URL = 'https://www.ixi-audio.net/content/archive/2001_2004.html'
DRU_URL = 'https://www.druh.co.uk/current.html'


def chapter_cues(cues):
    """Keep the established montage chapter numbers stable for old and new masters."""
    from apps.ixi_history import C02B
    if len(cues) == 21:
        return cues
    if len(cues) == 22 and cues[2][2] == C02B:
        return cues[:2] + cues[3:]
    raise ValueError('Expected the 21 original history chapters, optionally with the David Bausola credit after the founders.')


def credit_card(path, width, height):
    """The real 2002 DRU performance photo and micWorld screenshot, credited.

    Original images are 132×99; use at most 2× enlargement at 1080p.
    No identification of individuals in the archival photograph is asserted.
    """
    lines = [
        ('David Bausola', 86, 100, 'black'),
        ('The Media Centre, Huddersfield', 56, 205, 'black'),
        ('October – December 2002', 45, 277, 'black'),
        ('ixi performing live  /  micWorld', 30, 588, 'black'),
        ('“Huddersfield rocks!”', 58, 690, '0xc32d16'),
        ('ixi news archive, 2002', 34, 770, 'black'),
        ('Images: Digital Research Unit archive – druh.co.uk', 29, 845, '0x555555'),
    ]
    scale = height / 1080
    filters = []
    for i, (line, size, y, colour) in enumerate(lines):
        txt = path.parent / f'archive-line-{i}.txt'
        txt.write_text(line, encoding='utf-8')
        filters.append(f"drawtext=textfile='{txt.name}':font='DejaVu Sans':fontsize={max(8,round(size*scale))}:fontcolor={colour}:x=(w-tw)/2:y={round(y*scale)}")
    assets=Path(__file__).resolve().parents[1]/'assets'/'history'
    photo,app=(assets/'huddersfield-ixi-live.png',assets/'huddersfield-micworld.png')
    iw,ih=max(2,round(264*min(1.,scale))),max(2,round(198*min(1.,scale)))
    gap=round(34*scale);left=(width-2*iw-gap)//2;top=round(365*scale)
    graph=(f'[1:v]scale={iw}:{ih}:flags=neighbor[photo];[2:v]scale={iw}:{ih}:flags=neighbor[app];'
           f'[0:v][photo]overlay={left}:{top}[a];[a][app]overlay={left+iw+gap}:{top},'+','.join(filters)+'[v]')
    # Use relative text-file names in filters (no user path interpolation).
    import subprocess
    subprocess.run(['ffmpeg','-hide_banner','-v','error','-y','-f','lavfi','-i',f'color=white:s={width}x{height}:r=30',
                    '-i',str(photo),'-i',str(app),'-filter_complex_threads','1','-filter_complex',graph,
                    '-map','[v]','-frames:v','1','-threads','1',str(path.resolve())],cwd=path.parent,check=True)


def update_metadata(text):
    from apps.ixi_history import BAUSOLA_DESCRIPTION
    if 'David Bausola' not in text:
        text = text.replace('Thor Magnusson.', 'Thor Magnusson. '+BAUSOLA_DESCRIPTION, 1)
    links=''.join(url+'\n' for url in (DRU_URL,ARCHIVE_URL) if url not in text)
    if links:
        text = text.replace('https://www.ixi-audio.net/\n', 'https://www.ixi-audio.net/\n'+links, 1)
    return text


def insert_credit(source, tracks, diagnostic, synth=None):
    """Insert precisely measured new speech and a matching picture into the master.

    Cut in the quiet interval after the original founders sentence, add a new
    standalone SRT cue in every language, and shift every later cue by the same
    integral frame count. No old speech is synthesized or replaced here.
    """
    from apps.ixi_history import C02, C02B, TRANSLATIONS
    source, diagnostic = Path(source), Path(diagnostic)
    tracks = list(map(Path, tracks))
    all_cues = [read_srt(path) for path in tracks]
    if len(all_cues) != 4 or any(len(c) != len(all_cues[0]) for c in all_cues):
        raise ValueError('Expected matching EN/ES/IS/EU history captions.')
    cues = all_cues[0]
    chapter_cues(cues)
    if len(cues) == 22:
        return source, tracks  # idempotent on a freshly recorded or edited master
    if cues[1][2] != C02:
        return source, tracks  # unrelated legacy/test script, no safe insertion point
    if any([c[:2] for c in lang] != [c[:2] for c in cues] for lang in all_cues[1:]):
        raise ValueError('History language track timings disagree.')
    cut_frame = math.ceil((cues[1][1]+.12)*FPS)
    cut = cut_frame/FPS
    if cut > cues[2][0]-.08:
        raise ValueError('No safe gap after the founders sentence for the David Bausola insertion.')
    diagnostic.mkdir(parents=True, exist_ok=True)
    result=diagnostic/'history-bausola-master.mp4'
    if result.exists():raise ValueError('Refusing to overwrite an existing history credit master.')
    meta=probe(source)
    video=next(s for s in meta['streams'] if s['codec_type']=='video')
    width,height=video['width'],video['height']
    total_frames=round(float(video.get('duration',media_duration(source)))*FPS)
    if video.get('r_frame_rate')=='30/1' and str(video.get('nb_frames','')).isdigit():total_frames=int(video['nb_frames'])
    if not 0<cut_frame<total_frames:raise ValueError('History credit is outside the master.')
    if synth is None:synth,_=standard_synth('en')
    with tempfile.TemporaryDirectory(prefix='.history-credit-',dir=diagnostic) as work:
        work=Path(work);voice=work/'spoken.wav';stem=work/'stem.wav';card=work/'archive.png';candidate=work/'new.mp4'
        synth(speech_text(C02B,'en'),voice)
        pcm,spoken,_=speech_pcm(voice,60.,1.)
        lead=round(.18*RATE);count=math.ceil((lead/RATE+spoken+.35)*FPS)
        added=count/FPS
        samples=count*(RATE//FPS)
        with wave.open(str(stem),'wb') as out:
            out.setparams((1,2,RATE,0,'NONE','not compressed'))
            out.writeframes(b'\0\0'*lead+pcm+b'\0\0'*(samples-lead-len(pcm)//2))
        credit_card(card,width,height)
        # Trim the same exact frame/sample position on both old tracks. Keep
        # old picture and audio content on either side of the insertion.
        first_samples=cut_frame*(RATE//FPS);total_samples=total_frames*(RATE//FPS)
        chain=(f'[0:v]fps={FPS},split[vhead][vtail];'
               f'[vhead]trim=end_frame={cut_frame},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v0];'
               f'[vtail]trim=start_frame={cut_frame}:end_frame={total_frames},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v2];'
               f'[1:v]fps={FPS},trim=end_frame={count},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v1];'
               '[v0][v1][v2]concat=n=3:v=1:a=0[v];'
               f'[0:a]aresample={RATE},aformat=channel_layouts=stereo,apad,asplit[ahead][atail];'
               f'[ahead]atrim=end_sample={first_samples},asetpts=PTS-STARTPTS[a0];'
               f'[atail]atrim=start_sample={first_samples}:end_sample={total_samples},asetpts=PTS-STARTPTS[a2];'
               '[2:a]pan=stereo|c0=c0|c1=c0,asetpts=PTS-STARTPTS[a1];'
               '[a0][a1][a2]concat=n=3:v=0:a=1[a]')
        ffmpeg('-y','-i',source,'-loop','1','-framerate',FPS,'-i',card,'-i',stem,
               '-filter_complex_threads','1','-filter_complex',chain,'-map','[v]','-map','[a]',
               '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-c:a','aac','-b:a','256k','-movflags','+faststart',candidate)
        streams=probe(candidate)['streams'];v=next(s for s in streams if s['codec_type']=='video');a=next(s for s in streams if s['codec_type']=='audio')
        if int(v['nb_frames'])!=total_frames+count or a['channels']!=2 or abs(media_duration(candidate)-(total_frames+count)/FPS)>.12:
            raise RuntimeError('History credit insertion failed duration or stereo verification.')
        start=cut+lead/RATE;end=start+spoken
        revised=[]
        for lang,old,text in zip(('en','es','is','eu'),all_cues,[C02B,*TRANSLATIONS[C02B]]):
            updated=old[:2]+[[start,end,text]]+[[a+added,b+added,t] for a,b,t in old[2:]]
            path=diagnostic/f'history-bausola-{lang}.srt'
            path.write_text('\n'.join(f'{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n' for i,(a,b,t) in enumerate(updated,1)),encoding='utf-8')
            revised.append(path)
        candidate.replace(result)
    (diagnostic/'history-bausola.json').write_text(json.dumps({'source':str(source),'insertion_frame':cut_frame,'added_frames':count,'speech_start':start,'speech_end':end,'archive':ARCHIVE_URL,'residency_reference':DRU_URL},indent=2)+'\n')
    print(f'Inserted David Bausola credit ({added:.1f}s); existing narration and footage retained.',flush=True)
    return result,revised
