"""Non-destructive tutorial annotations tied to the real native interaction log."""
from __future__ import annotations
import math
from pathlib import Path


def ass_time(seconds):
    cs=round(max(0,seconds)*100)
    h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'


def ease_points(a,b,steps):
    """Minimum-jerk travel; slow arrival/departure rather than teleporting."""
    for i in range(1,steps+1):
        t=i/steps;f=t*t*t*(10+t*(-15+6*t))
        yield tuple(round(x+(y-x)*f) for x,y in zip(a,b))


def ring(radius,thickness):
    """Transparent-centred vector ring (opposite winding for the hole)."""
    def polygon(r,reverse=False):
        angles=range(32) if not reverse else reversed(range(32))
        pts=[(round(radius+r*math.cos(i*math.tau/32)),
              round(radius+r*math.sin(i*math.tau/32))) for i in angles]
        return 'm %d %d l '%pts[0]+' '.join(f'{x} {y}' for x,y in pts[1:])
    return polygon(radius)+' '+polygon(radius-thickness,True)


def corners(w,h,arm,thickness):
    """Four open corner brackets, leaving every control and label readable."""
    t=thickness;a=min(arm,w//2,h//2)
    if a<=t:return ''
    def poly(pts):
        return 'm %d %d l '%pts[0]+' '.join(f'{x} {y}' for x,y in pts[1:])
    pts=[(0,0),(a,0),(a,t),(t,t),(t,a),(0,a)]
    return ' '.join(poly([(w-x if flip_x else x,h-y if flip_y else y)
                          for x,y in (pts if flip_x==flip_y else reversed(pts))])
                    for flip_x,flip_y in [(False,False),(True,False),(False,True),(True,True)])


def write_marks_ass(path,marks,duration):
    """Draw cursor halo and short focus brackets at captured-window coordinates.

    Draw before landscape scaling, so aspect ratio and padding never displace
    annotations. Only use actual pointer positions and measured card bounds.
    """
    w,h=marks['size'];scale=max(.65,h/950)
    radius=round(18*scale);thick=max(2,round(3*scale))
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Mark,DejaVu Sans,20,&H0000B8FF,&H0000B8FF,&H00202020,&H00000000,0,0,0,0,100,100,0,0,1,1.3,0,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines=[]
    def emit(layer,a,b,tags,drawing):
        a=max(0,a);b=min(b,duration)
        if round(b*100)<=round(a*100) or not drawing:return
        lines.append(f'Dialogue: {layer},{ass_time(a)},{ass_time(b)},Mark,,0,0,0,,'
                     +'{'+tags+r'\p1}'+drawing+r'{\p0}')
    def inside(p):return 0<=p[0]<w and 0<=p[1]<h
    points=marks.get('pointer',[])
    for i,(start,x,y) in enumerate(points):
        # Stay visible briefly after a gesture, but disappear during listening.
        nxt=points[i+1] if i+1<len(points) else None
        end=min(start+.85,nxt[0] if nxt else duration)
        if not inside((x,y)):continue
        if nxt and 0<nxt[0]-start<=.15 and inside(nxt[1:]):
            tags=rf'\move({x-radius},{y-radius},{nxt[1]-radius},{nxt[2]-radius})'
        else:tags=rf'\pos({x-radius},{y-radius})'
        emit(2,start,end,tags,ring(radius,thick))
    for start,x,y in marks.get('clicks',[]):
        if not inside((x,y)):continue
        r=radius+round(8*scale)
        emit(3,start,start+.24,rf'\pos({x-r},{y-r})\alpha&H25&',ring(r,thick))
    focus=marks.get('focus',[])
    for i,(start,end,x,y,ww,hh) in enumerate(focus):
        # Replace the previous rectangle if the control moves or another is
        # addressed. Never leave a stale rectangle on a folded inspector.
        if i+1<len(focus):end=min(end,focus[i+1][0])
        x1=max(1,x);y1=max(1,y);x2=min(w-1,x+ww);y2=min(h-1,y+hh)
        if x2-x1<12 or y2-y1<12:continue
        emit(1,start,end,rf'\pos({x1},{y1})',corners(x2-x1,y2-y1,round(22*scale),thick))
    Path(path).write_text(header+'\n'.join(lines)+'\n',encoding='utf-8')
    return len(lines)
