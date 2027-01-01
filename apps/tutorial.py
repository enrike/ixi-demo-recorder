"""Dedicated tutorial takes for Lauki 0.5.0 and Clinamen 0.1.1.

Coordinates below are derived from the exact published source revisions,
not the pre-0.5 demo's inspector. Ordinary demo profiles remain unchanged.
"""
import json
import math
import os
import time
import shutil
import subprocess
import re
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
from engine.tutorial_audio import validate_common_audio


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
        self.order = list(self.heights)

    def cards(self):
        y = 6
        tops = {}
        for name in self.order:
            h=self.heights[name]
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
                 region_end=P(R-5,y+121),reverse=P(R-(R-L)/6,y+208),
                 mute_on=P(L+(R-L-18)/2-19,y+281),mute_off=P(L+(R-L-18)/2-57,y+281),
                 lock_on=P(R-21,y+281),lock_off=P(R-21,y+281))
        y=tops['sampling']
        c.update(source=P(R-25,y+39),gain=P(L+95,y+65),
                 threshold_off=P(L+65,y+86),into_off=P(R-57,y+116),
                 record=P((L+R)/2,y+144))
        y=tops['sessions']
        c.update(import_session=P(R-25,y+39),save=P(R-76,y+39),
                 session_list=P(L+95,y+39),remove_session=P(R-112,y+39),new_session=P(L+40,y+64))
        y=tops['settings']
        c.update(grid=P(L+85,y+92),pitch_low=P(L+(R-L)/3,y+55),
                 pitch_high=P(L+2*(R-L)/3,y+55),
                 image=P(R-50,y+155),image_amount=P(L+90,y+182),
                 limiter=P(R-38,y+190+(50 if self.image else 0)),
                 reset_default=P(R-52,y+260+(50 if self.image else 0)))
        return c


class TutorialTake:
    translations=TRANSLATIONS
    @property
    def take_id(self):
        return self.slug

    voiceover=False  # One narration mix is made only after both real takes.
    def scene_actions(self):
        # Resolve the entire storyboard before opening Xvfb or starting audio.
        # A misspelled action must not fail halfway through a long take.
        actions=[]
        for key in ORDER[self.take_id][1:]:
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
        texts=[SCENES[key][2] for key in ORDER[self.take_id]]
        speech.prepare_many(texts)
        self.tutorial_lengths={text:speech.prepare(text) for text in texts}
        self.env['XCURSOR_SIZE']='48'
        os.environ['XCURSOR_SIZE']='48'

    def perform(self):
        for key,action in self.scene_actions():
            self.scene(key,action)

    def start_capture(self):
        first=SCENES[ORDER[self.take_id][0]]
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

    def select_lauki_pad(self,name):
        # Escape clears the selection without playing/stopping any pads.
        self.key('Escape')
        self.x('keydown','Shift_L')
        try:self.click_pad(name)
        finally:self.x('keyup','Shift_L')

    def empty_field_point(self, candidates, occupied, clearance=36):
        """Choose a nearby blank point, avoiding controls and recent clicks.

        All positions are in desktop pixels. Use only a known background
        action; the caller supplies the current native object positions.
        """
        history=getattr(self,'_background_clicks',[])
        pointer=self.pointer()
        safe=[p for p in candidates if all(math.dist(p,q)>=clearance for q in occupied)]
        if not safe:
            raise RuntimeError('No safe background point in tutorial field.')
        fresh=[p for p in safe if all(math.dist(p,q)>=55 for q in history[-3:])]
        point=min(fresh or safe,key=lambda p:math.dist(p,pointer))
        self._background_clicks=(history+[point])[-3:]
        return point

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
                    'save':'sessions','session_list':'sessions','remove_session':'sessions','new_session':'sessions',
                    'mute_on':'pad','mute_off':'pad','lock_on':'pad','lock_off':'pad','limiter':'settings','reset_default':'settings','grid':'settings','pitch_high':'settings',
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
        expected=[SCENES[k][2] for k in ORDER[self.take_id]]
        if [c[2] for c in self.cues]!=expected:
            raise RuntimeError('Incomplete tutorial take; refusing montage.')
        # Keep the annotation log even if the late audio validation fails.
        (self.diagnostic/'tutorial-marks.json').write_text(json.dumps(self.marks,separators=(',',':'))+'\n')
        if self.take_id=='lauki-common':
            validate_common_audio(self.raw,self.cues,self.diagnostic)
        else:
            self.check_raw_audio()
        self.audio_by_scene(self.raw,duration)
        target=self.diagnostic/'tutorial-source.mkv'
        self.raw.replace(target)
        (self.diagnostic/'tutorial-cues.json').write_text(json.dumps({
            'app':self.take_id,'scenes':self.cues,'duration':duration,
            'source':'native-tutorial'},indent=2,ensure_ascii=False)+'\n')
        print('Complete tutorial take:',target,flush=True)


class TutorialLauki(TutorialTake,LaukiRecorder):
    geometry_class=TutorialLaukiGeometry
    version='v0.5.0 tutorial'

    def select_pad(self,name):
        self.select_lauki_pad(name)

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


class TutorialLaukiCommon(TutorialLauki):
    """Additional independent take; previous Lauki/Clinamen footage is reused."""
    take_id='lauki-common'

    def shortcuts(self):
        # Actual keyboard-driven playback and guides. R is explained but
        # not used here (the original take already demonstrates sampling).
        self.focus_control('play')
        self.key('space');self.hold(1)
        self.key('space');self.hold(1)
        self.key('g');self.hold(.7);self.key('g');self.hold(.7)
        self.focus_control('rec_wav');self.move(self.controls['rec_wav']);self.hold(2)

    def drag_files(self):
        # The GTK widget exports a real local file URI via XDND. It is not
        # a mock of the instrument or a simulated import.
        path=self.extra[0]
        proc=self.proc('audio-file-drag','/usr/bin/python3',
                       Path(__file__).resolve().parents[1]/'engine'/'tutorial_file_drag.py',path)
        def window():
            p=subprocess.run(['xdotool','search','--onlyvisible','--name','^Tutorial audio files$'],
                             capture_output=True,text=True)
            return p.stdout.splitlines()[0] if p.returncode==0 and p.stdout.strip() else None
        try:
            win=wait_for(window,'GTK audio file source',10)
            self.x('windowmove',win,self.geo.ax+20,self.geo.ay+35)
            self.hold(.7)
            info=output('xwininfo','-id',win)
            def value(k):return int(re.search(rf'{k}:\s*(-?\d+)',info)[1])
            p=(value('Absolute upper-left X')+value('Width')//2,
               value('Absolute upper-left Y')+value('Height')//2)
            self.select_pad('B')
            self.x('windowactivate','--sync',win);self.hold(.4)
            self.drag(p,self.pad('B'),2.6)
            self.hold(.8)
        finally:
            proc.terminate();proc.wait(timeout=5)
        self.x('windowactivate','--sync',self.win)
        self.click_pad('B');self.hold(1.4)

    def right_drag(self,a,b,all_settings=False):
        self.move(a);self.hold(.25);self.point_event('clicks',a)
        if all_settings:self.x('keydown','Shift_L')
        try:
            self.x('mousedown',3)
            try:self.walk_pointer(a,b,2.1)
            finally:self.x('mouseup',3)
        finally:
            if all_settings:self.x('keyup','Shift_L')
        self.hold(.5)

    def copy_items(self):
        self.key('Escape')
        # Contrast an item menu and a field menu without executing either.
        self.click(self.pad('B'),3);self.hold(3.2);self.key('Escape')
        points=[self.geo.pad((x,y)) for x in (-.82,-.60,-.36,-.12,.12,.36,.60,.82)
                for y in (-.82,-.60,-.36,-.12,.12,.36,.60,.82)]
        point=self.empty_field_point(points,[self.pad(k) for k in self.pos],clearance=80)
        self.click(point,3);self.hold(4);self.key('Escape')
        self.right_drag(self.pad('B'),self.pad('C'))
        self.click_pad('C');self.hold(1)
        self.right_drag(self.pad('B'),self.pad('D'),all_settings=True)
        self.click_pad('D');self.hold(1)
        # Verify the actual external file drop and both copies through the
        # native saved state, rather than assuming a gesture succeeded.
        self.card('sessions',True)
        before=session_candidates(self.work)
        saved=NativeRecorder.save_native(self)
        found=new_native_session(self.work,before,self.app_name)
        if not found:raise RuntimeError('Common tutorial proof session not saved.')
        self.proof_path=found[0]
        pads=dict(zip(PTS,saved.get('pads',[])))
        for key in ('B','C','D'):
            if self.extra[0].stem not in str(pads[key].get('sample',{}).get('name','')):
                raise RuntimeError(f'Native file drop/copy was not applied to pad {key}.')
        self.card('sessions',False)

    def mute_lock(self):
        self.select_pad('B')
        self.ctrl('mute_on');self.hold(1.3);self.ctrl('mute_off');self.hold(1)
        self.ctrl('lock_on');self.hold(.8)
        self.ctrl('lock_off');self.hold(.8)
        self.key('Escape')

    def reorder(self):
        g=self.geo
        def grip(name):
            tops,_=g.cards()
            return (round((g.left+g.right)/2),g.ay+tops[name]+2)
        # Move the closed SETTINGS card before SAMPLING and then back.
        self.focus_rect(g.left-10,g.ay+g.cards()[0]['settings'],g.right-g.left+20,30)
        self.drag(grip('settings'),(grip('sampling')[0],grip('sampling')[1]+2),1.6)
        g.order.remove('settings');g.order.insert(g.order.index('sampling'),'settings')
        self.controls=g.controls();self.hold(.8)
        tops,_=g.cards()
        self.drag(grip('settings'),(grip('sessions')[0],g.ay+tops['sessions']+30),1.6)
        g.order=list(g.heights);self.controls=g.controls();self.hold(.8)

    def presets(self):
        self.card('sessions',True)
        # Four factory presets plus the imported layout and proof session.
        for index in (0,1,2,3):
            self.select_combo('session_list',index,6);self.hold(.7)
        self.ctrl('import_session');self.choose(self.proof_path);self.hold(.6)
        self.click_pad('A');self.hold(1)

    def session_tools(self):
        # Reload the current selection and remove the saved proof entry from
        # the list; its JSON remains available for reimport.
        self.select_combo('session_list',5,6);self.hold(.6)
        self.ctrl('remove_session');self.hold(.7)
        if not self.proof_path.is_file():raise RuntimeError('Session file unexpectedly removed.')
        self.card('sessions',False)
        self.card('settings',True)
        self.ctrl('reset_default');self.hold(.6);self.ctrl('reset_default');self.hold(.8)
        self.geo.order=list(self.geo.heights)
        self.geo.open.update(pad=True,control=True,settings=True)
        self.controls=self.geo.controls()
        self.card('control',False);self.card('settings',False);self.card('sessions',True)
        self.ctrl('new_session');self.hold(.6);self.ctrl('new_session');self.hold(.8)
        self.ctrl('import_session');self.choose(self.proof_path)
        self.card('sessions',False);self.click_pad('A');self.hold(1.3)

    def limiter(self):
        # Keep the limiter enabled. Highlight it rather than deliberately
        # driving the recorded signal into clipping.
        self.card('settings',True)
        self.focus_control('limiter');self.move(self.controls['limiter']);self.hold(2.5)
        self.ctrl('master_low');self.hold(.8)
        a,b=self.controls['master_low'],self.controls['master_high']
        # Double-click returns Lauki's master to its native 0 dB
        # default; an arbitrary central slider position is very quiet.
        p=((a[0]+b[0])//2,a[1]);self.move(p);self.point_event('clicks',p)
        self.x('click','--repeat',2,1);self.hold(.8)
        self.card('settings',False)

    def audio_setup(self):
        # JUCE's custom standalone title bar Options menu opens its real
        # audio settings dialog. Do not change the active JACK device.
        g=self.geo
        self.click((g.x+35,g.y+14));self.hold(.5)
        self.key('Down');self.key('Return')
        def dialog():
            found=subprocess.run(['xdotool','search','--onlyvisible','--name','Audio.*Settings'],capture_output=True,text=True)
            return found.stdout.strip().splitlines()[-1] if found.returncode==0 and found.stdout.strip() else None
        win=wait_for(dialog,'native audio settings dialog',8)
        self.hold(4)
        self.x('windowclose',win)
        wait_for(lambda:output('xdotool','getactivewindow').strip()==self.win,'audio settings close',8)
        self.hold(2)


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


TAKES={'lauki':TutorialLauki,'lauki-common':TutorialLaukiCommon,'clinamen':TutorialClinamen}
