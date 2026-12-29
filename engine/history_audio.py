"""Use only genuine app stereo audio, never the second narrator."""
from array import array
import math
import subprocess as sp
import sys
import wave

RATE=48000

def gaps(cues,length,pad=.35):
    out=[];cursor=0.
    for a,b,*_ in cues:
        if a-pad>cursor:out.append((cursor,a-pad))
        cursor=max(cursor,b+pad)
    if length>cursor:out.append((cursor,length))
    return out

def closest_offset(preferred,length,clip,intervals,lo,hi):
    """Prefer a full voice-free shot; otherwise maximize safe audible overlap."""
    hi=max(lo,min(hi,length-clip))
    candidates=[max(lo,min(hi,preferred))]
    for a,b in intervals:
        for x in (a,b-clip,max(a,min(b-clip,preferred))):
            candidates.append(max(lo,min(hi,x)))
    def score(x):
        return (sum(max(0,min(x+clip,b)-max(x,a)) for a,b in intervals),-abs(x-preferred))
    return max(candidates,key=score)

def audio_activity(path):
    """Find real audible source passages, not gaps in an unrelated SRT.

    Score 0.5s stereo blocks at 24kHz; the final mix still uses 48kHz.
    Only used to select a cut offset: all natural pauses inside the chosen
    passage remain in the final mix.
    """
    rate=24000;block=rate  # two channels x half a second
    raw=sp.check_output(['ffmpeg','-v','error','-i',str(path),'-map','0:a:0',
                         '-ac','2','-ar',str(rate),'-f','s16le','-'])
    pcm=array('h');pcm.frombytes(raw)
    if sys.byteorder!='little':pcm.byteswap()
    levels=[]
    for i in range(0,len(pcm),block):
        part=pcm[i:i+block]
        if part:levels.append(math.sqrt(sum(x*x for x in part)/len(part)))
    threshold=max(20.,max(levels,default=0.)*.04)
    ranges=[]
    for i,level in enumerate(levels):
        if level<threshold:continue
        a=i*.5;b=min((i+1)*.5,len(pcm)/(rate*2))
        if ranges and ranges[-1][1]==a:ranges[-1]=(ranges[-1][0],b)
        else:ranges.append((a,b))
    return ranges


# Keep the instrument present during speech rather than nearly muting it.
APP_TARGET_DBFS=-17.
APP_PEAK_DBFS=-5.
APP_DUCK_DB=5.


def write_bed(path,cuts,cues,length,fps):
    """Sample-aligned app sound, crossfaded and ducked under documentary speech."""
    spoken=[(a,b) for a,b,*_ in cues]
    duck_depth=1.-10**(-APP_DUCK_DB/20)
    pos=0;written=0
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','not compressed'))
        def silence(n):
            while n>0:
                k=min(n,RATE);out.writeframesraw(bytes(k*4));n-=k
        for cut in cuts:
            cut['app_audio_seconds']=0.
            cut['app_audio_status']='no-clean-source' if not cut.get('audio_intervals') else 'silent-excerpt'
            cut_energy=0;cut_samples=0
            start=cut['start_frame']/fps
            offset=cut['source_start'];seconds=(cut['end_frame']-cut['start_frame'])/fps
            for a,b in cut.get('audio_intervals',[]):
                a=max(a,offset);b=min(b,offset+seconds)
                if b-a<.25:continue
                t=start+a-offset
                raw=sp.check_output(['ffmpeg','-v','error','-ss',str(a),'-i',cut['audio_source'],
                    '-t',str(b-a),'-map','0:a:0','-ac','2','-ar',str(RATE),'-f','s16le','-'])
                pcm=array('h');pcm.frombytes(raw)
                if sys.byteorder!='little':pcm.byteswap()
                n=min(len(pcm)//2,round((b-a)*RATE))
                if n<1:continue
                rms=math.sqrt(sum(x*x for x in pcm)/(len(pcm) or 1))
                peak=max(abs(x) for x in pcm)
                if rms<12 or peak<80:continue
                # Audible in pauses and only 5 dB lower under speech; preserve stereo.
                gain=min(16.,(32768*10**(APP_TARGET_DBFS/20))/rms,(32768*10**(APP_PEAK_DBFS/20))/peak)
                target=round(t*RATE)
                if target<pos:
                    skip=pos-target
                    if skip>=n:continue
                    del pcm[:2*skip];n-=skip;target=pos;t=target/RATE
                silence(target-pos)
                relevant=[(x,y) for x,y in spoken if x<t+n/RATE+.4 and y>t-.4]
                fade=min(round(.18*RATE),n/2)
                for i in range(n):
                    x=t+i/RATE
                    duck=1.
                    for u,v in relevant:
                        if u-.15<=x<=v+.35:
                            amt=min(1.,(x-u+.15)/.15,(v+.35-x)/.35)
                            duck=min(duck,1.-duck_depth*amt)
                    g=gain*duck*min(1.,i/fade,(n-1-i)/fade)
                    pcm[2*i]=round(pcm[2*i]*g);pcm[2*i+1]=round(pcm[2*i+1]*g)
                del pcm[2*n:]
                cut_energy+=sum(x*x for x in pcm);cut_samples+=len(pcm)
                cut['app_audio_seconds']+=n/RATE
                cut['app_audio_status']='mixed'
                if sys.byteorder!='little':pcm.byteswap()
                out.writeframesraw(pcm.tobytes());pos=target+n;written+=n
            cut['app_audio_seconds']=round(cut['app_audio_seconds'],3)
            if cut_samples and cut_energy:
                cut['app_audio_rms_dbfs']=round(20*math.log10(math.sqrt(cut_energy/cut_samples)/32768),2)
        silence(max(0,round(length*RATE)-pos))
    return written/RATE
