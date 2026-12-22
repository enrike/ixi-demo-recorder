"""Shared utilities for native recording."""
import math, struct, subprocess as sp, time, wave
from pathlib import Path
SAMPLE_RATE = 48000

def run(*args, **kw):
    return sp.run([str(x) for x in args], check=True, text=True, **kw)


def output(*args):
    return run(*args, stdout=sp.PIPE, stderr=sp.PIPE).stdout


def sleep(s):
    time.sleep(s)


def wait_for(fn, label, timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try:
            value=fn()
            if value: return value
        except (sp.CalledProcessError, ValueError, OSError, IndexError, sp.TimeoutExpired): pass
        sleep(.2)
    raise RuntimeError('Timed out: '+label)


def write_sample(path:Path, kind:str, duration:float):
    """Original, synthesized demonstration sounds. Actual audio playback is exclusively Lauki."""
    n=round(duration*SAMPLE_RATE)
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,SAMPLE_RATE,0,'NONE','not compressed'))
        data=bytearray()
        for i in range(n):
            t=i/SAMPLE_RATE
            if kind=='Wood':
                phase=t%0.5; dec=math.exp(-phase*15)
                x=(math.sin(2*math.pi*155*phase)+.42*math.sin(2*math.pi*467*phase)+.15*math.sin(2*math.pi*1217*phase))*dec
                x*=.095*min(1,phase/.007)
            elif kind=='Glass':
                phase=t%1.; dec=math.exp(-phase*3.8)
                x=.095*(math.sin(2*math.pi*261.626*phase)+.4*math.sin(2*math.pi*523.252*phase)+.2*math.sin(2*math.pi*1046.504*phase))*dec*min(1,phase/.009)
            else:
                x=.045*(math.sin(2*math.pi*130.813*t)+.45*math.sin(2*math.pi*196*t+.45*math.sin(t*7))+.22*math.sin(2*math.pi*392*t))*(.62+.38*math.sin(2*math.pi*t/duration))
            x*=min(1,t/.01,(duration-t)/.03)
            data+=struct.pack('<h', int(max(-1,min(1,x))*32767))
        w.writeframes(data)
    return {'name':path.stem,'duration':duration,'path':str(path.resolve())}


