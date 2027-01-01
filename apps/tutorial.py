"""Dedicated tutorial takes for Lauki 0.5.0 and Clinamen 0.1.1.

Coordinates below are derived from the exact published source revisions,
not the pre-0.5 demo's inspector. Ordinary demo profiles remain unchanged.
"""
import json
import shutil
from pathlib import Path

from apps.lauki_current import LaukiRecorder
from apps.lauki import Geometry as LaukiGeometry, PTS
from apps.clinamen_native import ClinamenRecorder, Geometry as ClinamenGeometry
from apps._native import NativeRecorder, session_candidates, new_native_session
from apps.tutorial_text import ORDER, SCENES, TRANSLATIONS
from engine.captions import media_duration
from engine.recorder import finalize_cues
from engine.util import run, sleep, wait_for, write_sample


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
        super().prepare_narration()

    def perform(self):
        for key,action in self.scene_actions():
            self.scene(key,action)

    def start_capture(self):
        first=SCENES[ORDER[self.slug][0]]
        self.intro_caption=first[2]
        self.intro_seconds=first[1]
        super().start_capture()

    def scene(self, key, action):
        chapter, seconds, en, *_=SCENES[key]
        self.begin(key,en)
        self.hold(2)
        action()
        self.hold(max(4,seconds-(self.elapsed()-self.cues[-1][0])))
        self.end_scene()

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
        self.click_pad('C');self.hold(3)
        self.ctrl('play');self.hold(3)
        self.ctrl('play');self.hold(3)
        self.ctrl('master_low');self.hold(3)
        self.ctrl('master_high');self.hold(4)

    def cards(self):
        self.card('pad',False);self.hold(3)
        self.card('settings',True);self.hold(3)
        self.card('settings',False)
        self.card('pad',True);self.hold(4)

    def load(self):
        # New samples are loaded through the real native file chooser, not
        # inserted into the performance after recording.
        for path in self.extra:
            self.ctrl('load');self.choose(path);self.hold(2)
        # There are three original fixtures and two newly imported sounds.
        # The menu starts with the empty entry, followed by library items.
        self.select_pad('B');self.select_combo('sample',4,6);self.click_pad('B')
        self.hold(4)
        self.select_pad('D');self.select_combo('sample',5,6);self.click_pad('D')
        self.hold(5)

    def region(self):
        self.select_pad('A')
        x,y=self.controls['region_end']
        self.drag((x,y),(round((self.geo.left+self.geo.right)/2),y),2)
        self.hold(5);self.ctrl('reverse');self.hold(5)

    def pitch(self):
        self.move_pad('A',(.50,0));self.hold(3)
        self.move_pad('A',(.50,.55));self.hold(3)
        self.card('settings',True)
        x,y=self.controls['pitch_high']
        self.drag((x,y),(x+34,y),1.5)
        self.select_combo('grid',2,4);self.hold(4)
        self.move_pad('C',(.1,.45));self.hold(3)
        self.select_combo('grid',3,4);self.hold(4)
        self.card('settings',False)

    def sampling(self):
        self.select_pad('F')
        self.card('sampling',True)
        self.select_combo('source',3,5)
        # Double-click sets the threshold to Off and Gain stays at its default.
        self.x('mousemove',*self.controls['threshold_off'],'click','--repeat',2,1)
        self.ctrl('into_off')
        self.ctrl('record');self.hold(7);self.ctrl('record');self.hold(4)
        self.resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),
                                'native resample',15)[-1]
        self.verify_sample_audio(self.resampled)
        shutil.copy2(self.resampled,self.diagnostic/'resampled.wav')
        self.card('sampling',False)
        self.click_pad('F');self.hold(5)
        self.click_pad('B');self.hold(4)

    def sessions(self):
        self.card('sessions',True)
        before=session_candidates(self.work)
        saved=NativeRecorder.save_native(self)
        found=new_native_session(self.work,before,self.app_name)
        if not found:raise RuntimeError('Saved session not found.')
        self.saved_path=found[0]
        self.check_tutorial_session(saved)
        self.hold(3)
        self.card('sessions',False)
        self.move_pad('A',(-.50,-.45));self.hold(3)
        self.card('sessions',True)
        self.ctrl('import_session');self.choose(self.saved_path)
        self.hold(4)
        self.card('sessions',False)
        # Import clears the running voices, so restart a known set explicitly.
        self.click_pad('A');self.click_pad('D');self.hold(3)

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
        self.ctrl('image');self.choose(self.score);self.hold(4)
        self.geo.image=True;self.controls=self.geo.controls()
        self.ctrl('image_amount');self.hold(3)
        self.key('g');self.hold(3)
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
        self.click(self.anchor(0));self.hold(3)
        self.x('keydown','Shift_L')
        try:self.click(self.anchor(3))
        finally:self.x('keyup','Shift_L')
        self.hold(3)
        # Drag from empty space across the two left anchors.
        self.drag(self.geo.point((.08,.24)),self.geo.point((.41,.80)),2.5)
        self.hold(4)
        # PadCard::rows: volume is the first row after the header.
        y=self.geo.ay+6+28+10
        x=self.geo.panel_x+19+44+40
        self.drag((x,y),(x+70,y),1.5);self.hold(5)
        self.key('Escape');self.hold(4)

    def menu(self):
        self.click(self.anchor(2),3);self.hold(7)
        self.key('Escape');self.hold(3)

    def wav(self):
        self.release();self.hold(3)
        NativeRecorder.record_wav(self,seconds=8)
        path=next(self.home.rglob('clinamen_*.wav'))
        shutil.copy2(path,self.diagnostic/'performance.wav')

    def help(self):
        self.ctrl('panel');self.hold(4)
        self.key('h');self.hold(6)
        self.key('Escape');self.ctrl('panel');self.hold(4)


TAKES={'lauki':TutorialLauki,'clinamen':TutorialClinamen}
