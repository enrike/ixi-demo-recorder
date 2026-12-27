"""Full-bleed social videos from the actual captured desktop/browser pixels."""
import base64
import json
import math
import subprocess
import tempfile
from pathlib import Path
from .audio import normalization_plan, verify_normalization, write_report
from .captions import ass_stamp, media_duration
from .util import run, output

SIZE = (1080,1920)
# Original ixi audio logo, from ixiaudio/ixiaudio.github.io/content/images/ixi_logo.gif
# Git blob 27980e0e026120ebb3c6acd39a30e24ab40db974. Embedded to keep rendering offline.
LOGO_GIF = (
    "R0lGODlhLAAcAJECAP9mAP///////wAAACH5BAEAAAIALAAAAAAsABwAAAKi"
    "lIGpae29InhCWupszCh4D3wgglWdiDJmmKKByrGuyJytC6/zvPC7mtj9gjhh"
    "RDi00ZAKJo+Ykj2Z0k8Tp0Riq6Nsl6t9QWlj6zX8BZ/JOnRNXR4dvNv5k06a"
    "g80T+xauFwYEhzcRl2RyR0hntMa3iBZVOBm5pTjVSHVZ+eX0xynmuPRZObjH"
    "deSWF1hE1ncoSREnlaMhUWK7IJu7isHbZ1AAADs="
)
HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,DejaVu Sans,46,&H00FFFFFF,&H00FFFFFF,&H0026201B,&H8026201B,-1,0,0,0,100,100,0,0,1,3,1,7,176,160,154,1
Style: Website,DejaVu Sans,36,&H00FFFFFF,&H00FFFFFF,&H0026201B,&H8026201B,0,0,0,0,100,100,0,0,1,2.5,1,7,72,160,222,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def branding_times(duration):
    return min(4,duration/3), max(duration-4,duration*2/3)

def write_vertical_ass(cues, folder, name, url='www.ixi-audio.net'):
    """Only identification and URL: never burn the internal scene captions."""
    def event(a,b,style,text):
        return f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},{style},,0,0,0,,{text}'
    end=cues[-1][1]
    intro,outro=branding_times(end)
    events=[event(0,intro,'Title',name),event(outro,end,'Title',name),
            event(outro,end,'Website',url)]
    (folder/'vertical.ass').write_text(HEADER+'\n'.join(events)+'\n',encoding='utf-8')
    (folder/'ixi-logo.gif').write_bytes(base64.b64decode(LOGO_GIF,validate=True))

DEMO_BAND = 120
DEMO_HEADER = HEADER.replace(
    '[Events]',
    'Style: DemoCaption,DejaVu Sans,40,&H00FFFFFF,&H00FFFFFF,&H001B2026,&H001B2026,0,0,0,0,100,100,0,0,1,1,0,2,36,36,10,1\n[Events]'
)

def write_vertical_demo_ass(cues,folder):
    """Two lines of small subtitles in a dedicated bottom strip."""
    events=[]
    for a,b,txt in cues:
        text=txt.replace(chr(10),chr(92)+'N')
        events.append(f'Dialogue: 0,{ass_stamp(a)},{ass_stamp(b)},DemoCaption,,0,0,0,,{text}')
    (folder/'vertical.ass').write_text(DEMO_HEADER+'\n'.join(events)+'\n',encoding='utf-8')

def demo_graph():
    # 390:650 == 1080:1800, so no letterboxing or clipping of the real
    # mobile interface. The thin lower strip never covers its widgets.
    return ('[0:v]setpts=PTS-STARTPTS,scale=1080:1800:force_original_aspect_ratio=decrease:'
            'force_divisible_by=2,pad=1080:1920:(ow-iw)/2:0:color=0x1b2026,'
            'setsar=1,ass=vertical.ass[v]')


def pan_expression(marks):
    """Piecewise cosine easing between recorded normalized centres."""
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

def source_geometry(src):
    info=json.loads(output('ffprobe','-v','error','-select_streams','v:0',
                          '-show_entries','stream=width,height','-of','json',src))['streams'][0]
    return info['width'],info['height']

def camera_marks(camera_file,field_file,width,height):
    if camera_file.is_file():
        marks=json.loads(camera_file.read_text())
    elif field_file.is_file():
        # Older complete capture without a motion path: centre the real field.
        x,y,fw,fh=json.loads(field_file.read_text())
        marks=[[0,min(1,max(0,(x+fw/2)/width)),min(1,max(0,(y+fh/2)/height))]]
    else:marks=[[0,.5,.5]]
    if any(len(m) not in (2,3) for m in marks):raise ValueError('Invalid camera mark')
    return [[m[0],m[1],m[2] if len(m)==3 else .5] for m in marks]

def full_bleed_graph(src, camera_file, field_file, duration):
    # Largest even exact 9:16 crop. Nothing padded, stretched or simulated.
    width,height=source_geometry(src)
    unit=min(width//18,height//32)
    if unit<1:raise ValueError('Capture too small for a portrait crop')
    w,h=18*unit,32*unit
    marks=camera_marks(camera_file,field_file,width,height)
    x=f"clip(iw*({pan_expression([[m[0],m[1]] for m in marks])})-ow/2,0,iw-ow)"
    # Old FishTank diagnostic paths have only x; centre the vertical crop.
    y=f"clip(ih*({pan_expression([[m[0],m[2] if len(m)==3 else .5] for m in marks])})-oh/2,0,ih-oh)"
    intro,outro=branding_times(duration)
    return (f"[0:v]setpts=PTS-STARTPTS,crop={w}:{h}:x='{x}':y='{y}',"
            'scale=1080:1920:flags=lanczos,setsar=1[app];'
            '[1:v]format=rgba,scale=88:56:flags=neighbor[logo];'
            f"[app][logo]overlay=72:150:eof_action=repeat:enable='lt(t,{intro:.3f})+gte(t,{outro:.3f})',"
            'ass=vertical.ass[v]')

def encode_vertical(src, final, cues, name, audio_options=None, url='www.ixi-audio.net', demo_cues=None):
    src=Path(src).resolve();final=Path(final).resolve()
    duration=media_duration(src)
    graph=demo_graph() if demo_cues is not None else full_bleed_graph(src,final.parent/'vertical-camera.json',final.parent/'vertical-field.json',duration)
    fade=f'afade=t=out:st={max(0,duration-1.5):.3f}:d=1.5'
    audio_filter,report=normalization_plan(src,fade,**(audio_options or {}))
    report_path=final.parent/'loudness.json';write_report(report_path,report)
    with tempfile.TemporaryDirectory(prefix='ixi-portrait-') as tmp:
        folder=Path(tmp)
        if demo_cues is not None:
            write_vertical_demo_ass(demo_cues,folder)
            extra_inputs=[]
        else:
            write_vertical_ass(cues,folder,name,url)
            extra_inputs=['-i',folder/'ixi-logo.gif']
        run('ffmpeg','-hide_banner','-y','-loglevel','warning','-i',src,*extra_inputs,
            '-filter_complex_threads','1','-filter_complex',graph,'-map','[v]','-map','0:a:0',
            '-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p',
            '-af',audio_filter,'-c:a','aac','-b:a','256k','-movflags','+faststart',final,cwd=folder)
    if demo_cues is not None:
        for i in sorted({0,len(demo_cues)//2,len(demo_cues)-1}):
            a,b,_=demo_cues[i]
            pixels=subprocess.run(['ffmpeg','-v','error','-ss',str((a+min(b,duration))/2),
                                   '-i',str(final),'-vf','crop=1080:120:0:1800,format=gray',
                                   '-frames:v','1','-f','rawvideo','-pix_fmt','gray','-'],
                                  check=True,capture_output=True).stdout
            if len(pixels)!=1080*DEMO_BAND or sum(v>180 for v in pixels)<100:
                raise RuntimeError('Vertical demo subtitle missing from the bottom strip')
        print('Vertical demo subtitles verified.',flush=True)
    verify_normalization(final,report,report_path)


