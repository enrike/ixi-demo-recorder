"""Common multilingual tracks, fixed English band and hybrid encoding."""
from pathlib import Path
import json, re, subprocess, tempfile
from .util import run, output
from .audio import normalization_plan, verify_normalization, write_report

INTRO = 'ixi audio is an experimental music software and artistic research project.'
FORMATS = "Available for Windows, macOS and Linux\nas a standalone app or plug-in (VST3, LV2 and AU)."
FORMAT_TRANSLATIONS = [
  "Disponible para Windows, macOS y Linux\ncomo aplicación autónoma o plugin (VST3, LV2 y AU).",
  "Fæst fyrir Windows, macOS og Linux\nsem sjálfstætt forrit eða viðbót (VST3, LV2 og AU).",
  "Windows, macOS eta Linuxerako eskuragarri,\naplikazio autonomo edo plugin gisa (VST3, LV2 eta AU)."
]
FORMAT_DESCRIPTION = "Available for Windows, macOS and Linux as standalone applications and plug-ins in VST3, LV2 and AU formats (AU is macOS-only; formats vary by platform)."
DOWNLOAD = 'Download at www.ixi-audio.net.'
LANGUAGES = ('en', 'es', 'is', 'eu')
# Spanish, Icelandic and Basque translations, in that order. Timing is shared.
def stamp(sec):
    ms=int(round(max(0,sec)*1000))
    h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def write_captions(cues, folder, prefix, translations):
    """Write UTF-8 SRT files with identical recorded-action timestamps."""
    tracks={lang:[] for lang in LANGUAGES}
    for i,(a,b,english) in enumerate(cues,1):
        localized=translations[english]
        if b<=a:raise ValueError(f'Caption {i} has invalid timing: {a}..{b}')
        for lang,txt in zip(LANGUAGES,(english,*localized)):
            tracks[lang].append(f'{i}\n{stamp(a)} --> {stamp(b)}\n{txt}\n')
    for lang,lines in tracks.items():
        (folder/f'{prefix}-{lang}.srt').write_text('\n'.join(lines),encoding='utf-8')


def localized_cues(cues, translations, language='en'):
    """Select the permanent subtitle language, preserving the recorded timing."""
    index=LANGUAGES.index(language)
    if index==0:return cues
    return [[a,b,translations[english][index-1]] for a,b,english in cues]


def read_srt(path):
    """Read the UTF-8 SRT emitted by this recorder, preserving exact timing."""
    def seconds(stamp_text):
        h,m,s=stamp_text.split(':')
        return int(h)*3600+int(m)*60+float(s.replace(',','.'))
    cues=[]
    for block in re.split(r'\n\s*\n',path.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines()
        if len(lines)<3 or not lines[0].isdigit():
            raise ValueError(f'Invalid SRT cue in {path}: {block[:80]}')
        a,b=lines[1].split(' --> ')
        start,end=seconds(a),seconds(b)
        if end<=start:raise ValueError(f'Invalid SRT timing in {path}')
        cues.append([start,end,'\n'.join(lines[2:])])
    if not cues:raise ValueError(f'No caption cues in {path}')
    return cues


def ass_stamp(sec):
    cs=int(round(max(0,sec)*100));h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'


def write_fixed_english(cues, folder):
    """Keep the permanent caption line(s) below the app, above the player caption area."""
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,34,&H00FFFFFF,&H00FFFFFF,&H001B2026,&H001B2026,0,0,0,0,100,100,0,0,1,1,0,2,70,70,146,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    events=[]
    for a,b,txt in cues:
        text=txt.replace('\n',r'\N')
        events.append(f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},Default,,0,0,0,,{text}')
    (folder/'fixed-en.ass').write_text(header+'\n'.join(events)+'\n',encoding='utf-8')


def media_duration(path):
    return float(output('ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',path).strip())


def verify_fixed_captions(path, cues, language='en'):
    # Inspect rendered pixels in the band, not just the presence of SRT files.
    duration=media_duration(path)
    indexes=sorted(set((0,len(cues)//2,len(cues)-1)))
    for i in indexes:
        a,b,_=cues[i]
        t=(a+min(b,duration))/2
        if t<a or t>=duration:
            raise RuntimeError(f'Caption {i+1} falls outside the video.')
        cmd=['ffmpeg','-v','error','-ss',str(t),'-i',str(path),'-vf',
             'crop=1920:80:0:858,format=gray','-frames:v','1','-f','rawvideo','-pix_fmt','gray','-']
        buf=subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout
        if len(buf)!=1920*80 or sum(v>180 for v in buf)<70:
            raise RuntimeError(f'Fixed {language} caption not visible at {t:.2f}s.')
    print(f'Fixed {language} captions verified in rendered frames.',flush=True)


def encode_hybrid(src, final, cues, from_clean=False, baked_language='en', audio_options=None):
    """Render permanent captions, leaving a separate lower area for optional captions.

    The previous clean version had its 970-pixel content at the top; crop that
    known padding when converting it. Retain the original AAC audio unchanged
    on a conversion. A fresh capture uses actual JACK PCM audio with a
    measured constant gain, preserving dynamics and the final fade.
    """
    src=Path(src).resolve();final=Path(final).resolve()
    if src==final:raise ValueError('Refusing to overwrite source footage.')
    with tempfile.TemporaryDirectory(prefix='ixi-caption-') as tmp:
        folder=Path(tmp);write_fixed_english(cues,folder)
        filt='setpts=PTS-STARTPTS,'+('crop=1920:970:0:0,' if from_clean else '')+'scale=1920:854:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:0:color=0x1b2026,ass=fixed-en.ass'
        if from_clean:
            audio=['-c:a','copy']
        else:
            fade=f'afade=t=out:st={max(0,media_duration(src)-1.5):.3f}:d=1.5'
            audio_filter,report=normalization_plan(src,fade,**(audio_options or {}))
            report_path=final.parent/'loudness.json'
            write_report(report_path,report)
            audio=['-af',audio_filter,'-c:a','aac','-b:a','256k']
        run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,'-vf',filt,'-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p',*audio,'-movflags','+faststart',final,cwd=folder)
    verify_fixed_captions(final,cues,baked_language)
    if not from_clean:verify_normalization(final,report,report_path)


def hybrid_from_clean(source):
    source=Path(source).resolve()
    if not source.is_file():raise RuntimeError('Clean MP4 not found: '+str(source))
    if source.stem.endswith('-hybrid'):raise RuntimeError('Select the original clean MP4, not the hybrid output.')
    meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',source))
    video=next(s for s in meta['streams'] if s['codec_type']=='video')
    audio=next(s for s in meta['streams'] if s['codec_type']=='audio')
    if (video['width'],video['height'])!=(1920,1080) or audio['channels']!=2:
        raise RuntimeError('Expected the previous clean 1920x1080 stereo MP4 from this recorder.')
    captions=source.with_name(source.stem+'-en.srt')
    cues=read_srt(captions)
    final=source.with_name(source.stem+'-hybrid.mp4')
    encode_hybrid(source,final,cues,from_clean=True)
    print('Hybrid video:',final,flush=True)
    print('Original video and four SRT files retained.',flush=True)



