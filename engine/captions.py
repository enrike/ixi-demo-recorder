"""Common multilingual tracks, permanent overlays and hybrid encoding."""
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


LANDSCAPE_LAYOUT = 'full-height-separated-v1'
SEPARATED_MARGIN = 204
HISTORY_URL_MARGIN = 150  # lower than other demos; reserve ~14% height for CC
LANDSCAPE_FILTER = ('scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,'
                    'pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x1b2026,setsar=1')
SEPARATED_STYLE = ('Style: Default,DejaVu Sans,34,&H00FFFFFF,&H00FFFFFF,&H00000000,'
                   '&H64000000,0,0,0,0,100,100,0,0,1,3,1,2,80,80,'+str(SEPARATED_MARGIN)+',1')


def write_fixed_english(cues, folder, legacy_band=False, margin=None):
    """Permanent primary language, raised above the usual player subtitles.

    legacy_band is only for tests or historical layout verification.
    """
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
    if not legacy_band:
        style=SEPARATED_STYLE if margin is None else SEPARATED_STYLE.rsplit(',',2)[0]+f',{margin},1'
        header=re.sub(r'^Style: Default,.*$',style,header,flags=re.M)
    events=[]
    for a,b,txt in cues:
        text=txt.replace('\n',r'\N')
        events.append(f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},Default,,0,0,0,,{text}')
    (folder/'fixed-en.ass').write_text(header+'\n'.join(events)+'\n',encoding='utf-8')


def media_duration(path):
    return float(output('ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',path).strip())


def verify_fixed_captions(path, cues, language='en', legacy_band=False, margin=None):
    """Match actual decoded white glyphs and dark outlines to the ASS mask.

    A bright GUI alone cannot pass: test both the letter interiors and the
    outline at their exact locations on representative frames. Render the
    reference on neutral gray, independent of the application's background.
    """
    duration=media_duration(path)
    indexes=sorted(set((0,len(cues)//2,len(cues)-1)))
    with tempfile.TemporaryDirectory(prefix='ixi-caption-check-') as tmp:
        folder=Path(tmp);write_fixed_english(cues,folder,legacy_band=legacy_band,margin=margin)
        for i in indexes:
            a,b,_=cues[i]
            t=(a+min(b,duration))/2
            if t<a or t>=duration:
                raise RuntimeError(f'Caption {i+1} falls outside the video.')
            # The reference frame's PTS must land in the exact caption cue.
            # Use millisecond time base rather than a 1 fps rounded timestamp.
            ref=run_frame(['-f','lavfi','-i','color=c=gray:s=1920x1080:r=30',
                '-vf',f'settb=1/1000,setpts=PTS+{round(t*1000)},ass=fixed-en.ass,format=gray'],folder)
            actual=run_frame(['-ss',str(t),'-i',str(Path(path).resolve()),'-vf','format=gray'],folder)
            white=[j for j,v in enumerate(ref) if v>=235]
            dark=[j for j,v in enumerate(ref) if v<=55]
            if len(white)<20 or len(dark)<20:
                raise RuntimeError(f'Cannot verify reference caption {i+1} at {t:.2f}s.')
            if not legacy_band and max(white)//1920>=1080-(SEPARATED_MARGIN if margin is None else margin)+4:
                raise RuntimeError('Permanent caption extends below its reserved overlay position.')
            # The H.264 render and conversions can soften antialiased edges.
            # Solid glyph cores and outlines remain readily distinguishable.
            if (sum(actual[j]>=180 for j in white)/len(white)<.80 or
                sum(actual[j]<=95 for j in dark)/len(dark)<.70):
                raise RuntimeError(f'Fixed {language} caption not visible at {t:.2f}s.')
    print(f'Fixed {language} captions verified in rendered frames.',flush=True)


def run_frame(args, folder):
    cmd=['ffmpeg','-v','error',*args,'-frames:v','1','-f','rawvideo','-pix_fmt','gray','-']
    buf=subprocess.check_output(cmd,cwd=folder)
    if len(buf)!=1920*1080:raise RuntimeError('Could not decode a 1920×1080 caption check frame.')
    return buf


def encode_hybrid(src, final, cues, from_clean=False, baked_language='en', audio_options=None):
    """Render full-height, aspect-preserving picture with raised permanent captions.

    The previous clean version had its 970-pixel content at the top; crop that
    known padding when converting it. Retain the original AAC audio unchanged
    on a conversion. A fresh capture uses actual JACK PCM audio with a
    measured constant gain, preserving dynamics and the final fade.
    """
    src=Path(src).resolve();final=Path(final).resolve()
    if src==final:raise ValueError('Refusing to overwrite source footage.')
    with tempfile.TemporaryDirectory(prefix='ixi-caption-') as tmp:
        folder=Path(tmp);write_fixed_english(cues,folder)
        filt='setpts=PTS-STARTPTS,'+('crop=1920:970:0:0,' if from_clean else '')+LANDSCAPE_FILTER+',ass=fixed-en.ass'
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


NARRATED_LAYOUT = 'full-height-narrated-v1'
INSTRUMENT_LAYOUT = 'full-height-instrument-v1'
END_URL = 'www.ixi-audio.net'

def closing_url_cues(duration):
    return [[max(0,duration-5),duration,END_URL]]

def encode_narrated_picture(src,final,audio_options=None,url_margin=None,silent_audio=False):
    """Render a full-height app with only the final URL, not explanations."""
    src=Path(src).resolve();final=Path(final).resolve()
    duration=media_duration(src);url=closing_url_cues(duration)
    if src==final:raise ValueError('Refusing to overwrite the input.')
    with tempfile.TemporaryDirectory(prefix='ixi-url-') as tmp:
        folder=Path(tmp);write_fixed_english(url,folder,margin=url_margin)
        picture=['-vf','setpts=PTS-STARTPTS,'+LANDSCAPE_FILTER+',ass=fixed-en.ass',
                 '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p']
        report_path=final.parent/'loudness.json'
        if silent_audio:
            # Intentional digital silence for the website-only history master.
            # Do not amplify silence, keep browser sounds, or add music.
            run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,
                '-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-map','0:v:0','-map','1:a:0',
                *picture,'-t',f'{duration:.6f}','-c:a','aac','-b:a','256k','-movflags','+faststart',final,cwd=folder)
            report_path.write_text(json.dumps({'audio':'intentionally silent website base; narration added separately'},indent=2)+'\n')
        else:
            fade=f'afade=t=out:st={max(0,duration-1.5):.3f}:d=1.5'
            audio_filter,report=normalization_plan(src,fade,**(audio_options or {}))
            write_report(report_path,report)
            run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,*picture,
                '-af',audio_filter,'-c:a','aac','-b:a','256k','-movflags','+faststart',final,cwd=folder)
    verify_fixed_captions(final,url,'closing URL',margin=url_margin)
    if not silent_audio:verify_normalization(final,report,report_path)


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
    if final.exists():raise RuntimeError('Hybrid output already exists: '+str(final))
    encode_hybrid(source,final,cues,from_clean=True)
    print('Hybrid video:',final,flush=True)
    print('Original video and four SRT files retained.',flush=True)



