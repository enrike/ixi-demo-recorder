"""Source-calibrated helpers for the StockSynth and GrainBox native profiles."""
import json, math, random, struct, wave, shutil, re, subprocess
from pathlib import Path
from engine.recorder import Recorder
from engine.util import SAMPLE_RATE, sleep, wait_for, output

class PanelGeometry:
    """Common standalone framing and right inspector (44 px top bar)."""
    def __init__(self,x,y,w,h):
        self.x=x;self.y=y;self.w=w;self.h=h
        self.ex=x+4;self.ey=y+30;self.ew=w-8;self.eh=h-34
        self.pw=max(300,min(350,int(self.ew*.25)))
        self.aw=self.ew-self.pw-1;self.ah=self.eh-44
        self.ax=self.ex;self.ay=self.ey+44
        self.left=self.ex+self.ew-self.pw+18
        self.right=self.ex+self.ew-18- (8 if self.ah<self.panel_height else 0)

    def panel(self,x,y):
        return round(x),round(self.ay+y)

    def top_controls(self,voices_width):
        right=self.ex+self.ew-14
        master=voices_width+124+2*66+22+76+54+7*6
        return {'rec_wav':(right-112-60-64,self.ey+22),
                'play':(right-112-60-136-master-8-39,self.ey+22)}

    def validate(self):
        if self.ah<self.panel_height:
            raise RuntimeError(f'Inspector needs {self.panel_height}px; only {self.ah}px available.')

def make_sample(path,kind,duration,seed):
    """Deterministic original textures; only the native app plays the samples."""
    rng=random.Random(seed);smooth=0.0;data=bytearray()
    n=round(SAMPLE_RATE*duration)
    for i in range(n):
        t=i/SAMPLE_RATE
        noise=rng.uniform(-1,1);smooth=.97*smooth+.03*noise
        if kind in ('bell','bell2'):
            f=171 if kind=='bell' else 227
            env=.35+.65*math.exp(-t*1.6)
            v=env*(.16*math.sin(2*math.pi*f*t)+.07*math.sin(2*math.pi*f*2.71*t)+.04*math.sin(2*math.pi*f*4.09*t))
        elif kind=='pulse':
            env=.24+.76*(.5+.5*math.sin(2*math.pi*.71*t+.7*math.sin(2*math.pi*.23*t)))**4
            v=env*(.22*math.sin(2*math.pi*58*t)+.08*math.sin(2*math.pi*115*t))+.025*smooth
        elif kind=='air':
            v=.17*smooth+.045*(noise-smooth)*(.45+.55*math.sin(2*math.pi*.43*t)**2)+.04*math.sin(2*math.pi*307*t)
        elif kind=='crackle':
            env=.16
            for onset in (.02,.27,.68,.91,1.53,2.13,2.87):
                dt=t-onset
                if dt>=0:env+=.58*math.exp(-dt*38)
            v=env*(.19*(noise-smooth)+.08*math.sin(2*math.pi*937*t))
        elif kind=='granular-tone':
            section=min(4,int(t/(duration/5)))
            f=(97,149,221,167,113)[section]
            a=.68+.25*math.sin(2*math.pi*.32*t)+.07*math.sin(2*math.pi*1.13*t)
            v=a*(.20*math.sin(2*math.pi*f*t)+.09*math.sin(2*math.pi*f*2.013*t)+.05*math.sin(2*math.pi*f*3.71*t))+.02*smooth
        elif kind=='granular-metal':
            env=.20
            for onset in (.08,.41,1.15,1.91,2.03,3.55,4.87,5.08,6.42,7.71,8.52,9.14):
                dt=t-onset
                if dt>=0:env+=.65*math.exp(-dt*12)
            v=env*(.15*(noise-smooth)+.13*math.sin(2*math.pi*713*t)+.09*math.sin(2*math.pi*1131*t))+.04*math.sin(2*math.pi*131*t)
        else:raise ValueError(kind)
        v*=min(1.0,t/.015,(duration-t)/.025)
        data+=struct.pack('<h',int(max(-1,min(1,v))*32767))
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,SAMPLE_RATE,0,'NONE','not compressed'));w.writeframes(data)

def make_library(folder,specs):
    folder.mkdir(parents=True,exist_ok=True)
    paths=[]
    for i,(name,kind,duration) in enumerate(specs):
        path=folder/(name+'.wav');make_sample(path,kind,duration,230+i);paths.append(path)
    return paths

def sample_refs(paths):
    return [{'path':str(p.resolve()),'name':p.name} for p in paths]

def check_samples(paths):
    for path in paths:
        with wave.open(str(path)) as w:
            assert w.getnchannels()==1 and w.getframerate()==SAMPLE_RATE and w.getnframes()>SAMPLE_RATE

def session_candidates(root):
    """Fingerprint JSON files so an imported layout or stale state cannot pass."""
    candidates={}
    for path in root.rglob('*.json'):
        try:
            st=path.stat()
            candidates[path]=(st.st_mtime_ns,st.st_size)
        except OSError:
            continue
    return candidates

def new_native_session(root,before,app_name):
    """JUCE's save chooser can retain its suggested filename instead of ours."""
    files=session_candidates(root)
    for path in sorted(files,key=lambda p:files[p][0],reverse=True):
        if files[path]==before.get(path):continue
        try:state=json.loads(path.read_text(encoding='utf-8'))
        except (OSError,ValueError,UnicodeError):continue
        key={'StockSynth':'boxes','Slicer':'nodes','SpinDrum':'spins','Lauki':'pads'}.get(app_name,'spaces')
        if (isinstance(state,dict) and state.get('app')==app_name
            and (app_name=='Slicer' or state.get('savedAt')) and isinstance(state.get(key),list)
            and isinstance(state.get('samples'),list)):
            return path,state
    return None

class NativeRecorder(Recorder):
    """Shared proof helpers for the two newly added native profiles."""
    def prepare_app(self):
        self.geo.validate()
        self.ctrl('import');self.choose(self.layout);sleep(3)
        self.snapshot('00-loaded-layout')
        self.ctrl('play');sleep(1.5)
        self.snapshot('00-playing')

    def record_resample(self,seconds):
        self.select_combo('source',3,5)  # Source enum Output, native release
        self.ctrl('threshold_off')
        self.ctrl('record');self.hold(seconds);self.ctrl('record');self.hold(3)
        path=wait_for(lambda:next(iter(sorted(self.home.rglob('rec-*.wav'))),None),'native resampled WAV',15)
        self.verify_sample_audio(path)
        return path

    def save_native(self):
        # The native save dialog opens with a timestamped JSON name in the
        # directory of the imported session. Accept that default first:
        # ctrl+l is reliable for opening files, not all GTK save choosers.
        before=session_candidates(self.work)
        self.ctrl('save')
        wait_for(lambda:output('xdotool','getactivewindow').strip()!=self.win,'native save dialog')
        self.snapshot('session-save-dialog-default')
        self.key('Return')
        try:
            wait_for(lambda:output('xdotool','getactivewindow').strip()==self.win,'native save dialog close',10)
            found=wait_for(lambda:new_native_session(self.work,before,self.app_name),'native session export (default name)',8)
        except RuntimeError:
            # Retry with explicit pathname; do not bypass the proof checks.
            self.snapshot('session-save-default-failure')
            if output('xdotool','getactivewindow').strip()!=self.win:
                self.key('Escape')
                wait_for(lambda:output('xdotool','getactivewindow').strip()==self.win,'cancel save dialog',10)
            found=new_native_session(self.work,before,self.app_name)
            if not found:
                path=self.home/'Documents'/'Demo-performance.json'
                self.ctrl('save')
                wait_for(lambda:output('xdotool','getactivewindow').strip()!=self.win,'native save retry dialog')
                self.snapshot('session-save-dialog-retry')
                try:
                    self.choose(path)
                    found=wait_for(lambda:new_native_session(self.work,before,self.app_name),'native session export (explicit name)',12)
                except RuntimeError:
                    files=session_candidates(self.work)
                    (self.diagnostic/'session-export-files.txt').write_text('\n'.join(str(p.relative_to(self.work)) for p in files),encoding='utf-8')
                    raise
        path,state=found
        shutil.copy2(path,self.diagnostic/'saved-session.json')
        print('Native session exported:',path.name,flush=True)
        return state

    def record_wav(self,seconds=4):
        self.ctrl('rec_wav');self.hold(seconds);self.ctrl('rec_wav');self.hold(2)
        path=wait_for(lambda:next(iter(self.home.rglob(self.slug+'_*.wav')),None),'native Rec WAV',10)
        meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
        if not any(s.get('channels')==2 for s in meta['streams']):raise RuntimeError('Native performance WAV is not stereo.')
        info=subprocess.run(['ffmpeg','-hide_banner','-i',str(path),'-af','volumedetect','-f','null','-'],
                            capture_output=True,text=True,check=True).stderr
        (self.diagnostic/'performance-wav-volume.txt').write_text(info)
        level=re.search(r'max_volume:\s*(-?[\d.]+) dB',info)
        if not level or float(level[1]) < -55:raise RuntimeError('Native performance WAV is silent.')

    @staticmethod
    def names(state):
        return [Path(x.get('path','')).name for x in state.get('samples',[])]


class FoldingCards:
    """Track inspector fold state from a fresh isolated config, never from fake GUI."""
    def card(self,name,opened):
        if self.geo.open[name]!=opened:
            self.ctrl(name);sleep(.35)
            self.geo.open[name]=opened
            self.controls=self.geo.controls()

    def post_capture_check(self,check,restore_panel):
        """Diagnostics only, deliberately outside the captured performance.
        A portal/session failure must not discard a complete audio/video take.
        """
        try:
            restore_panel();sleep(.4);self.card('sessions',True)
            check()
            print('Native session diagnostic passed.',flush=True)
        except Exception as exc:
            (self.diagnostic/'session-proof-warning.txt').write_text(str(exc),encoding='utf-8')
            print('WARNING: Native session diagnostic failed; review the captured performance:',exc,flush=True)
