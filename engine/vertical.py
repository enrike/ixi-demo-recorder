"""Portrait renderer: real captured pixels only, with optional field close-ups."""
import json
import math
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

IMMERSIVE_HEADER = HEADER.replace(
    'Style: Title,DejaVu Sans,76', 'Style: Title,DejaVu Sans,32'
).replace('48,140,216,1', '48,140,1570,1').replace('48,140,1430,1', '48,140,1620,1')


def write_vertical_ass(cues, folder, name, immersive=False):
    def event(a,b,style,text):
        return f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},{style},,0,0,0,,{text.replace(chr(10), chr(92)+"N")}'
    end=cues[-1][1]
    if immersive:
        events=[event(0,end,'Title',name+' · ixi audio')]
    else:
        events=[event(0,end,'Brand','ixi audio'),event(0,end,'Title',name)]
    events.extend(event(a,b,'Caption',text) for a,b,text in cues)
    (folder/'vertical.ass').write_text((IMMERSIVE_HEADER if immersive else HEADER)+'\n'.join(events)+'\n',encoding='utf-8')

def pan_expression(marks):
    """Piecewise cosine easing between recorded normalized horizontal centres."""
    if not marks or any(len(m)!=2 or not all(math.isfinite(v) for v in m) or
                        m[0]<0 or not 0<=m[1]<=1 for m in marks):
        raise ValueError('Invalid portrait camera keyframes')
    if any(b[0]<=a[0] for a,b in zip(marks,marks[1:])):
        raise ValueError('Portrait camera keyframes must increase in time')
    expr=f'{marks[-1][1]:.6f}'
    for (a,x),(b,y) in reversed(list(zip(marks,marks[1:]))):
        ease=f'((1-cos(PI*clip((t-{a:.6f})/{b-a:.6f},0,1)))/2)'
        expr=f'if(lt(t,{b:.6f}),{x:.6f}+({y-x:.6f})*{ease},{expr})'
    return expr


def immersive_graph(src, camera_file):
    # Largest even 9:13 crop fitting the captured viewport; the remainder
    # of the 9:16 frame (360px) is reserved for subtitles. No fake UI, bars
    # on the sides, distortion, or changes to the recorded sound.
    info=json.loads(output('ffprobe','-v','error','-select_streams','v:0',
                          '-show_entries','stream=width,height','-of','json',src))['streams'][0]
    unit=min(info['width']//18,info['height']//26)
    if unit<1:raise ValueError('Capture too small for a portrait crop')
    w,h=18*unit,26*unit
    marks=json.loads(camera_file.read_text()) if camera_file.is_file() else [[0,.5]]
    x=f'clip(iw*({pan_expression(marks)})-ow/2,0,iw-ow)'
    return (f"[0:v]setpts=PTS-STARTPTS,crop={w}:{h}:x='{x}':y=ih-oh,"
            'scale=1080:1560:flags=lanczos,pad=1080:1920:0:0:color=0x1b2026,ass=vertical.ass[v]')


def encode_vertical(src, final, cues, name, english_cues, focus_captions=(), baked_language='en', audio_options=None, immersive=False):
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
    if immersive:
        graph=immersive_graph(src,final.parent/'vertical-camera.json')
    elif crop:
        active='+'.join(f'between(t,{a:.3f},{b:.3f})' for a,b in times)
        graph=f"[0:v]setpts=PTS-STARTPTS,split=2[a][b];[a]{scale}[full];[b]{crop},{scale}[field];[full][field]overlay=0:0:enable='{active}',{tail}"
    else:
        graph=f'[0:v]setpts=PTS-STARTPTS,{scale},{tail}'
    fade=f'afade=t=out:st={max(0,duration-1.5):.3f}:d=1.5'
    audio_filter,report=normalization_plan(src,fade,**(audio_options or {}))
    report_path=final.parent/'loudness.json';write_report(report_path,report)
    with tempfile.TemporaryDirectory(prefix='ixi-portrait-') as tmp:
        folder=Path(tmp);write_vertical_ass(cues,folder,name,immersive)
        run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,
            '-filter_complex_threads','1','-filter_complex',graph,'-map','[v]','-map','0:a:0',
            '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p',
            '-af',audio_filter,'-c:a','aac','-b:a','256k','-movflags','+faststart',final,cwd=folder)
    band_y=1610 if immersive else 1420
    band_h=190 if immersive else 220
    for i in sorted(set((0,len(cues)//2,len(cues)-1))):
        a,b,_=cues[i];when=(a+min(b,duration))/2
        pixels=subprocess.run(['ffmpeg','-v','error','-ss',str(when),'-i',str(final),
                               '-vf',f'crop=900:{band_h}:48:{band_y},format=gray','-frames:v','1',
                               '-f','rawvideo','-pix_fmt','gray','-'],check=True,capture_output=True).stdout
        if len(pixels)!=900*band_h or sum(v>180 for v in pixels)<70:
            raise RuntimeError(f'Fixed {baked_language} portrait caption not visible at {when:.2f}s.')
    print(f'Fixed {baked_language} portrait captions verified.',flush=True)
    verify_normalization(final,report,report_path)

