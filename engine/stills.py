"""Export a curated Instagram photo carousel from clean original capture pixels."""
import json
import math
import re
import tempfile
from pathlib import Path
from .vertical import camera_marks, source_geometry, pan_expression, branding_times
from .captions import media_duration
from .util import run

def validate_plan(plan,cues):
    texts={c[2] for c in cues}
    if not 4<=len(plan)<=6:raise ValueError('A social photo selection needs 4–6 images')
    names=set()
    for name,text,fraction,zoom in plan:
        if not re.fullmatch(r'[a-z0-9-]+',name) or name in names:
            raise ValueError('Invalid or duplicate photo name: '+name)
        if text not in texts or not 0<fraction<1 or not 1<=zoom<=1.5:
            raise ValueError('Invalid photo timing or zoom: '+name)
        names.add(name)

def centre_at(marks,t):
    # Same cosine easing as the portrait video renderer.
    if t<=marks[0][0]:return marks[0][1:]
    for a,b in zip(marks,marks[1:]):
        if t<=b[0]:
            f=(1-math.cos(math.pi*(t-a[0])/(b[0]-a[0])))/2
            return [a[i]+(b[i]-a[i])*f for i in (1,2)]
    return marks[-1][1:]

def crop_rect(width,height,centre,zoom):
    # Even, exact 4:5 crop with modest further magnification for details.
    unit=int(min(width//8,height//10)/zoom)
    if unit<1:raise ValueError('Capture too small for a 4:5 image')
    w,h=unit*8,unit*10
    x=min(width-w,max(0,round(width*centre[0]-w/2)))//2*2
    y=min(height-h,max(0,round(height*centre[1]-h/2)))//2*2
    return x,y,w,h

def export_stills(src,folder,diagnostic,cues,plan,app_name,rendered=False,rendered_band=0):
    src=Path(src).resolve();folder=Path(folder);diagnostic=Path(diagnostic)
    validate_plan(plan,cues)
    width,height=source_geometry(src);duration=media_duration(src)
    if rendered:
        if (width,height)!=(1080,1920):raise ValueError('Expected a full-screen portrait MP4')
        if rendered_band:
            if not 0<rendered_band<height:raise ValueError('Invalid subtitle band')
            height-=rendered_band
        marks=[[0,.5,.5]]
    else:marks=camera_marks(diagnostic/'vertical-camera.json',diagnostic/'vertical-field.json',width,height)
    # Reject corrupt paths using the same validation as the video encoder.
    for i in (1,2):pan_expression([[m[0],m[i]] for m in marks])
    selected={text:(a,b) for a,b,text in cues}
    out=folder/'instagram-stills';report=[]
    # Stage all the images before delivery, so no incomplete carousel is
    # published if decoding one of the source frames fails.
    with tempfile.TemporaryDirectory(prefix='ixi-stills-',dir=diagnostic) as tmp:
        tmp=Path(tmp)
        for i,(name,text,fraction,zoom) in enumerate(plan,1):
            a,b=selected[text]
            t=min(a+(b-a)*fraction,duration-.1)
            if t<a:raise ValueError('Photo timestamp outside recorded scene: '+name)
            centre=centre_at(marks,t)
            if rendered and not rendered_band:
                # The finished portrait already contains the camera move.
                # Avoid title/logo at both ends and prefer the lower part
                # of the frame for control-detail shots.
                intro,outro=branding_times(duration)
                lo=max(a,intro+.15);hi=min(b,outro-.15)
                if hi<=lo:raise ValueError('No unbranded frame in scene: '+name)
                t=min(hi,max(lo,t))
                centre=[.5,.65 if ('controls' in name or name in ('loop-gaps','range','resonant-plate')) else .5]
                zoom=1
            x,y,w,h=crop_rect(width,height,centre,zoom)
            path=tmp/f'{i:02d}-{app_name}-{name}.jpg'
            run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss',f'{t:.3f}',
                '-i',src,'-map','0:v:0','-an','-vf',
                f'crop={w}:{h}:{x}:{y},scale=1080:1350:flags=lanczos,setsar=1',
                '-frames:v','1','-q:v','2','-update','1',path)
            if not path.is_file() or source_geometry(path)!=(1080,1350):
                raise RuntimeError('Photo export failed: '+name)
            report.append({'file':path.name,'timestamp':round(t,3),'source_crop':[x,y,w,h]})
        out.mkdir(exist_ok=True)
        for item in report:(tmp/item['file']).replace(out/item['file'])
    (diagnostic/'instagram-stills.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'{len(report)} clean Instagram photos generated in {out}',flush=True)

