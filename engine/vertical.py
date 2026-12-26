"""Portrait renderer: real captured pixels only, with optional field close-ups."""
import json
import subprocess
import tempfile
from pathlib import Path
from .audio import normalization_plan, verify_normalization, write_report
from .captions import ass_stamp, media_duration
from .util import run, output

SIZE = (1080,1920)
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,DejaVu Sans,38,&H00FFFFFF,&H00FFFFFF,&H0026201B,&H0026201B,0,0,0,0,100,100,0,0,1,1,0,8,48,140,165,1
Style: Title,DejaVu Sans,76,&H00FFFFFF,&H00FFFFFF,&H0026201B,&H0026201B,-1,0,0,0,100,100,0,0,1,1,0,8,48,140,216,1
Style: Caption,DejaVu Sans,46,&H00FFFFFF,&H00FFFFFF,&H0026201B,&H0026201B,0,0,0,0,100,100,0,0,1,1,0,8,48,140,1430,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def write_vertical_ass(cues, folder, name):
    def event(a,b,style,text):
        return f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},{style},,0,0,0,,{text.replace(chr(10), chr(92)+"N")}'
    end=cues[-1][1]
    events=[event(0,end,'Brand','ixi audio'),event(0,end,'Title',name)]
    events.extend(event(a,b,'Caption',text) for a,b,text in cues)
    (folder/'vertical.ass').write_text(HEADER+'\n'.join(events)+'\n',encoding='utf-8')

def encode_vertical(src, final, cues, name, english_cues, focus_captions=(), baked_language='en', audio_options=None):
    src=Path(src).resolve();final=Path(final).resolve()
    duration=media_duration(src)
    # 900×1100 stage leaves room for the title, multilingual captions and
    # social media overlays. Never stretch or blindly crop the full interface.
    scale='scale=900:1100:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=900:1100:(ow-iw)/2:(oh-ih)/2:color=0x1b2026'
    frame=final.parent/'vertical-field.json'
    times=[(a,b) for a,b,text in english_cues if text in focus_captions]
    crop=None
    if frame.is_file() and times:
        x,y,w,h=json.loads(frame.read_text())
        info=json.loads(output('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',src))['streams'][0]
        if min(x,y)>=0 and min(w,h)>0 and x+w<=info['width'] and y+h<=info['height']:
            crop=f'crop={w}:{h}:{x}:{y}'
    tail='pad=1080:1920:48:310:color=0x1b2026,ass=vertical.ass[v]'
    if crop:
        active='+'.join(f'between(t,{a:.3f},{b:.3f})' for a,b in times)
        graph=f"[0:v]setpts=PTS-STARTPTS,split=2[a][b];[a]{scale}[full];[b]{crop},{scale}[field];[full][field]overlay=0:0:enable='{active}',{tail}"
    else:
        graph=f'[0:v]setpts=PTS-STARTPTS,{scale},{tail}'
    fade=f'afade=t=out:st={max(0,duration-1.5):.3f}:d=1.5'
    audio_filter,report=normalization_plan(src,fade,**(audio_options or {}))
    report_path=final.parent/'loudness.json';write_report(report_path,report)
    with tempfile.TemporaryDirectory(prefix='ixi-portrait-') as tmp:
        folder=Path(tmp);write_vertical_ass(cues,folder,name)
        run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,
            '-filter_complex_threads','1','-filter_complex',graph,'-map','[v]','-map','0:a:0',
            '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p',
            '-af',audio_filter,'-c:a','aac','-b:a','256k','-movflags','+faststart',final,cwd=folder)
    for i in sorted(set((0,len(cues)//2,len(cues)-1))):
        a,b,_=cues[i];when=(a+min(b,duration))/2
        pixels=subprocess.run(['ffmpeg','-v','error','-ss',str(when),'-i',str(final),
                               '-vf','crop=900:220:48:1420,format=gray','-frames:v','1',
                               '-f','rawvideo','-pix_fmt','gray','-'],check=True,capture_output=True).stdout
        if len(pixels)!=900*220 or sum(v>180 for v in pixels)<70:
            raise RuntimeError(f'Fixed {baked_language} portrait caption not visible at {when:.2f}s.')
    print(f'Fixed {baked_language} portrait captions verified.',flush=True)
    verify_normalization(final,report,report_path)
