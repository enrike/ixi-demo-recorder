"""Dedicated tutorial takes for Lauki 0.5.0 and Clinamen 0.1.1.

Coordinates below are derived from the exact published source revisions,
not the pre-0.5 demo's inspector. Ordinary demo profiles remain unchanged.
"""
import json
import math
import os
import time
import shutil
from pathlib import Path

from apps.lauki_current import LaukiRecorder
from apps.lauki import Geometry as LaukiGeometry, PTS
from apps.clinamen_native import ClinamenRecorder, Geometry as ClinamenGeometry
from apps._native import NativeRecorder, session_candidates, new_native_session
from apps.tutorial_text import ORDER, SCENES, TRANSLATIONS
from engine.captions import media_duration
from engine.recorder import finalize_cues
from engine.util import run, output, sleep, wait_for, write_sample
from engine.narration import PreparedSpeech, standard_synth
from engine.tutorial_marks import ease_points


def top_controls(g, master_width, value_width):
    """TopBar::resized, with all controls visible at the native width."""
    right = g.ex + g.ew - 14
    y = g.ey + 22
    mr = right - (32+8)*2 - (52+8) - (128+8)
    return {'panel': (right-40-16,y), 'help': (right-80-26,y),
            'rec_wav': (right-140-64,y),
            'play': (mr-master_width-8-39,y),
            'master_low': (mr-6-value_width-6-76+14,y),
            'master_high': (mr-6-value_width-6-12,y)}


class TutorialLaukiGeometry(LaukiGeometry):
    # v0.5.0 InspectorContent::layOut*, CardStack and FoldHead.
    heights = {'pad': 297, 'control': 89, 'sampling': 165,
               'sessions': 80, 'settings': 276}
    def __init__(self, x, y, w, h):
        super().__init__(x,y,w,h)
        self.open = dict(pad=True,control=True,sampling=False,sessions=False,settings=True)
        self.image = False

    def cards(self):
        y = 6
        tops = {}
        for name,h in self.heights.items():
            tops[name] = y
            y += (h + (50 if name=='settings' and self.image else 0)
                  if self.open[name] else 30) + 6
        return tops, y

    def controls(self):
        tops,total = self.cards()
        self.right = self.ex+self.ew-18-(8 if self.ah<total else 0)
        L,R,P=self.left,self.right,self.panel
        c={name:P(L+5,y+15) for name,y in tops.items()}
        c.update(top_controls(self,512,50))
        y=tops['pad']
        c.update(sample=P(R-20,y+41),load=P(L+35,y+70),
                 region_end=P(R-5,y+121),reverse=P(R-(R-L)/6,y+208))
        y=tops['sampling']
        c.update(source=P(R-25,y+39),gain=P(L+95,y+65),
                 threshold_off=P(L+65,y+86),into_off=P(R-57,y+116),
                 record=P((L+R)/2,y+144))
        y=tops['sessions']
        c.update(import_session=P(R-25,y+39),save=P(R-76,y+39))
        y=tops['settings']
        c.update(grid=P(L+85,y+92),pitch_low=P(L+(R-L)/3,y+55),
                 pitch_high=P(L+2*(R-L)/3,y+55),
                 image=P(R-50,y+155),image_amount=P(L+90,y+182))
        return c


class TutorialTake:
    translations=TRANSLATIONS
    voiceover=False  # One narration mix is made only after both real takes.
    def scene_actions(self):
        # Resolve the entire storyboard before opening Xvfb or starting audio.
        # A misspelled action must not fail halfway through a long take.
        actions=[]
        for key in ORDER[self.slug][1:]:
            action=getattr(self,key,None)
            if not callable(action):
                raise RuntimeError(f'{self.slug}: tutorial scene {key!r} has no callable action.')
            actions.append((key,action))
        return actions

    def prepare_narration(self):
        self.scene_actions()
        # Measure the actual English voice before recording; short scenes
        # must still fit the full sentence at its natural speed.
        synth,_=standard_synth('en')
        speech=PreparedSpeech(synth,self.work/'tutorial-speech','en')
        texts=[SCENES[key][2] for key in ORDER[self.slug]]
        speech.prepare_many(texts)
        self.tutorial_lengths={text:speech.prepare(text) for text in texts}
        self.env['XCURSOR_SIZE']='48'
        os.environ['XCURSOR_SIZE']='48'

    def perform(self):
        for key,action in self.scene_actions():
            self.scene(key,action)

    def start_capture(self):
        first=SCENES[ORDER[self.slug][0]]
        self.intro_caption=first[2]
        self.intro_seconds=max(8,self.tutorial_lengths[first[2]]+.7)
        g=self.geo
        self.marks={'size':[g.w//2*2,g.h//2*2],'pointer':[],'clicks':[],'focus':[]}
        super().start_capture()

    def scene(self, key, action):
        _,_,en,*_=SCENES[key]
        self.begin(key,en)
        self.hold(.45)
        action()
        # No fixed listening tail: only the time needed by the explanation
        # or a short settling pause. Audible changes get explicit holds.
        self.hold(max(.65,self.tutorial_lengths[en]+.8-(self.elapsed()-self.cues[-1][0])))
        self.end_scene()

    def marking(self):
        return getattr(self,'t0',None) is not None and hasattr(self,'marks')

    def point_event(self,kind,p):
        if self.marking():
            self.marks[kind].append([self.elapsed(),p[0]-self.geo.x,p[1]-self.geo.y])

    def pointer(self):
        values=dict(line.split('=',1) for line in output('xdotool','getmouselocation','--shell').splitlines() if '=' in line)
        return int(values['X']),int(values['Y'])

    def walk_pointer(self,a,b,duration):
        # Pace the actual X11 mouse events with an ease-in/ease-out path.
        # Avoid accumulating xdotool launch overhead in the requested time.
        steps=max(6,round(duration*28))
        start=time.monotonic()
        self.point_event('pointer',a)
        for i,p in enumerate(ease_points(a,b,steps),1):
            sleep(max(0,start+duration*i/steps-time.monotonic()))
            self.x('mousemove',*p)
            self.point_event('pointer',p)

    def move(self,p):
        if not self.marking():return super().move(p)
        a=self.pointer()
        distance=math.dist(a,p)
        if distance<2:
            self.point_event('pointer',p)
            return
        self.walk_pointer(a,p,max(.24,min(1.35,distance/630+.18)))

    def click(self,p,button=1):
        if not self.marking():return super().click(p,button)
        self.move(p);self.hold(.22)
        self.point_event('pointer',p);self.point_event('clicks',p)
        self.x('click',button);self.hold(.32)

    def drag(self,a,b,dur=2.2):
        if not self.marking():return super().drag(a,b,dur)
        self.move(a);self.hold(.20);self.point_event('clicks',a)
        self.x('mousedown',1)
        try:self.walk_pointer(a,b,max(1.0,dur*1.35))
        finally:self.x('mouseup',1)
        self.point_event('pointer',b);self.hold(.35)

    def focus_rect(self,x,y,w,h,seconds=3):
        if self.marking():
            t=self.elapsed()
            self.marks['focus'].append([t,t+seconds,x-self.geo.x,y-self.geo.y,w,h])

    def focus_control(self,name):
        if not self.marking():return
        g=self.geo
        if isinstance(g,TutorialLaukiGeometry):
            groups={'sample':'pad','load':'pad','region_end':'pad','reverse':'pad',
                    'source':'sampling','gain':'sampling','threshold_off':'sampling',
                    'into_off':'sampling','record':'sampling','import_session':'sessions',
                    'save':'sessions','grid':'settings','pitch_high':'settings',
                    'image':'settings','image_amount':'settings'}
            card=groups.get(name,name)
            if card in g.open:
                top,_=g.cards()
                height=(g.heights[card]+(50 if card=='settings' and g.image else 0)
                        if name!=card and g.open[card] else 30)
                self.focus_rect(g.left-10,g.ay+top[card],g.right-g.left+20,height)
                return
        # Top bar controls or individual control: a precise local bracket.
        if name in self.controls:
            x,y=self.controls[name]
            widths={'rec_wav':132,'play':82,'help':56,'panel':36,
                    'master_low':90,'master_high':90}
            width=widths.get(name,64)
            self.focus_rect(x-width//2,y-17,width,34)

    def ctrl(self,name):
        self.focus_control(name)
        return super().ctrl(name)

    def finish(self):
        self.close_capture()
        duration=media_duration(self.raw)
        finalize_cues(self.cues,duration)
        expected=[SCENES[k][2] for k in ORDER[self.slug]]
        if [c[2] for c in self.cues]!=expected:
            raise RuntimeError('Incomplete tutorial take; refusing montage.')
        self.check_raw_audio()
        self.audio_by_scene(self.raw,duration)
        target=self.diagnostic/'tutorial-source.mkv'
        self.raw.replace(target)
        (self.diagnostic/'tutorial-marks.json').write_text(json.dumps(self.marks,separators=(',',':'))+'\n')
        (self.diagnostic/'tutorial-cues.json').write_text(json.dumps({
            'app':self.slug,'scenes':self.cues,'duration':duration,
            'source':'native-tutorial'},indent=2,ensure_ascii=False)+'\n')
        print('Complete tutorial take:',target,flush=True)


class TutorialLauki(TutorialTake,LaukiRecorder):
    geometry_class=TutorialLaukiGeometry
    version='v0.5.0 tutorial'

    def prepare_files(self):
        super().prepare_files()
        self.extra=[]
        for name,kind in [('Tutorial bell','Glass'),('Tutorial pulse','Wood')]:
            p=self.work/'samples'/(name+'.wav')
            write_sample(p,kind,2.4);self.extra.append(p)
        # Original neutral graphic score; not a picture of the app.
        self.score=self.work/'Graphic score.png'
        run('convert','-size','960x720','xc:white','-stroke','#7a8990',
            '-strokewidth','3','-fill','none','-draw',
            'line 40,520 255,140 line 255,140 510,470 line 510,470 870,160 '
            'circle 255,140 300,140 circle 510,470 575,470 line 40,350 920,350',
            self.score)

    def prepare_app(self):
        # The controls are narrower only if a scrollbar is present. Fold
        # unrelated cards to keep every target visible; no automatic scrolling.
        self.card('control',False)
        super().prepare_app()
        self.snapshot('tutorial-ready')

    def transport(self):
        self.click_pad('C');self.hold(1.5)
        self.ctrl('play');self.hold(1.5)
        self.ctrl('play');self.hold(1.5)
        self.ctrl('master_low');self.hold(1.8)
        self.ctrl('master_high');self.hold(2)

    def cards(self):
        self.card('pad',False);self.hold(.7)
        self.card('settings',True);self.hold(.7)
        self.card('settings',False)
        self.card('pad',True);self.hold(.7)

    def load(self):
        # New samples are loaded through the real native file chooser, not
        # inserted into the performance after recording.
        for path in self.extra:
            self.ctrl('load');self.choose(path);self.hold(.7)
        # There are three original fixtures and two newly imported sounds.
        # The menu starts with the empty entry, followed by library items.
        self.select_pad('B');self.select_combo('sample',4,6);self.click_pad('B')
        self.hold(2)
        self.select_pad('D');self.select_combo('sample',5,6);self.click_pad('D')
        self.hold(2)

    def region(self):
        self.select_pad('A')
        self.focus_control('region_end')
        x,y=self.controls['region_end']
        self.drag((x,y),(round((self.geo.left+self.geo.right)/2),y),2)
        self.hold(2.5);self.ctrl('reverse');self.hold(2.5)

    def pitch(self):
        self.move_pad('A',(.50,0));self.hold(1.5)
        self.move_pad('A',(.50,.55));self.hold(1.5)
        self.card('settings',True)
        self.focus_control('pitch_high')
        x,y=self.controls['pitch_high']
        self.drag((x,y),(x+34,y),1.5)
        self.select_combo('grid',2,4);self.hold(1.5)
        self.move_pad('C',(.1,.45));self.hold(1.5)
        self.select_combo('grid',3,4);self.hold(2)
        self.card('settings',False)

    def sampling(self):
        self.select_pad('F')
        self.card('sampling',True)
        self.select_combo('source',3,5)
        # Double-click sets the threshold to Off and Gain stays at its default.
        self.focus_control('threshold_off')
        p=self.controls['threshold_off'];self.move(p);self.point_event('clicks',p)
        self.x('click','--repeat',2,1);self.hold(.35)
        self.ctrl('into_off')
        self.ctrl('record');self.hold(7);self.ctrl('record');self.hold(1.5)
        self.resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),
                                'native resample',15)[-1]
        self.verify_sample_audio(self.resampled)
        shutil.copy2(self.resampled,self.diagnostic/'resampled.wav')
        self.card('sampling',False)
        self.click_pad('F');self.hold(2.5)
        self.click_pad('B');self.hold(2)

    def sessions(self):
        self.card('sessions',True)
        before=session_candidates(self.work)
        saved=NativeRecorder.save_native(self)
        found=new_native_session(self.work,before,self.app_name)
        if not found:raise RuntimeError('Saved session not found.')
        self.saved_path=found[0]
        self.check_tutorial_session(saved)
        self.hold(.7)
        self.card('sessions',False)
        self.move_pad('A',(-.50,-.45));self.hold(.8)
        self.card('sessions',True)
        self.ctrl('import_session');self.choose(self.saved_path)
        self.hold(1)
        self.card('sessions',False)
        # Import clears the running voices, so restart a known set explicitly.
        self.click_pad('A');self.click_pad('D');self.hold(2)

    def check_tutorial_session(self,state):
        pads=state.get('pads',[])
        if len(pads)!=len(PTS):raise RuntimeError('Unexpected tutorial pad count.')
        by_name=dict(zip(PTS,pads))
        if not by_name['A'].get('reverse') or by_name['A'].get('trimEnd',1)>.96:
            raise RuntimeError('Tutorial region/reverse did not take effect.')
        names=[str(p.get('name','')) for p in state.get('samples',[])]
        if not all(any(p.stem in name for name in names) for p in self.extra):
            raise RuntimeError('Tutorial sample import did not take effect.')
        # Verify the library and the actual assignment, not just a WAV on disk.
        if not all('Tutorial ' in str(by_name[k].get('sample',{}).get('name','')) for k in ('B','D')):
            raise RuntimeError('Tutorial pads were not assigned the imported sounds.')
        if not str(by_name['F'].get('sample',{}).get('name','')).startswith('rec-'):
            raise RuntimeError('Tutorial resample was not assigned to pad F.')

    def image(self):
        self.card('settings',True)
        self.ctrl('image');self.choose(self.score);self.hold(1)
        self.geo.image=True;self.controls=self.geo.controls()
        self.ctrl('image_amount');self.hold(.8)
        self.key('g');self.hold(.8)
        self.card('settings',False)


class TutorialClinamen(TutorialTake,ClinamenRecorder):
    version='0.1.1 (15a3c66) tutorial'
    def prepare_app(self):
        super().prepare_app()
        # The base capture opens only Plate after importing the frozen scene.
        self.ctrl('plate');self.hold(.3)
        self.ctrl('settings');self.hold(.3)
        self.ctrl('pad');self.hold(.3)
        self.controls.update(top_controls(self.geo,450,54))
        self.snapshot('tutorial-ready')

    def anchor(self,index):
        p=self.pads[index]
        return self.geo.point((p['hx'],p['hy']))

    def selection(self):
        self.click(self.anchor(0));self.hold(.8)
        self.x('keydown','Shift_L')
        try:self.click(self.anchor(3))
        finally:self.x('keyup','Shift_L')
        self.hold(.8)
        # Drag from empty space across the two left anchors.
        self.drag(self.geo.point((.08,.24)),self.geo.point((.41,.80)),2.5)
        self.hold(.8)
        # PadCard::rows: volume is the first row after the header.
        y=self.geo.ay+6+28+10
        x=self.geo.panel_x+19+44+40
        self.focus_rect(self.geo.panel_x+8,self.geo.ay+6,self.geo.pw-16,115)
        self.drag((x,y),(x+70,y),1.5);self.hold(2.5)
        self.key('Escape');self.hold(.8)

    def menu(self):
        self.click(self.anchor(2),3);self.hold(3)
        self.key('Escape');self.hold(.7)

    def wav(self):
        self.release();self.hold(1.5)
        NativeRecorder.record_wav(self,seconds=8)
        path=next(self.home.rglob('clinamen_*.wav'))
        shutil.copy2(path,self.diagnostic/'performance.wav')

    def help(self):
        self.ctrl('panel');self.hold(1)
        self.key('h');self.hold(3)
        self.key('Escape');self.ctrl('panel');self.hold(1)


TAKES={'lauki':TutorialLauki,'clinamen':TutorialClinamen}
