"""Clinamen-specific native tutorial, calibrated to 0.1.1 (15a3c66).

Only one inspector card is open at a time; the storyboard's sentences are
separate measured narration cues. No synthetic soundtrack or web substitute.
"""
import json
import math
import os

from apps.clinamen_native import ClinamenRecorder, make_layout
from apps.tutorial import TutorialTake
from apps._native import make_sample
from engine.instrument_storyboard import load_storyboard, all_rows
from engine.narration import PreparedSpeech, standard_synth, speech_text
from engine.captions import media_duration
from engine.tutorial_audio import volume
from engine.util import output

CHAPTERS = load_storyboard('clinamen')
ROWS = all_rows(CHAPTERS)
TRANSLATIONS = {en: tuple(rest) for en, *rest in ROWS}
OUTRO = 6

# CardRows::next, Card::layOut and CardStack::layOut at 15a3c66.
# All earlier cards are folded, so their height is exactly 30 + 6.
def card_geometry(g, card):
    y = g.ay + 6 + 36 * g.cards.index(card)
    return g.panel_x + 18, g.ex + g.ew - 18, y

def cluster(g, index):
    return (.5 + (index % 4 - 1.5) * 32 / (600 * g.aw / g.ah),
            .5 + (index // 4 - .5) * 32 / 600)

def slider_point(g, card, offset, fraction, source=False):
    left,right,top = card_geometry(g, card)
    l = left + (62 if source else 44) + 6
    r = right - 52 - 6
    return round(l + 3 + fraction * (r-l-6)), top + offset

def validate_audio(path,cues,diagnostic):
    meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
    if not any(s['codec_type']=='video' for s in meta['streams']) or not any(
            s['codec_type']=='audio' and s['channels']==2 for s in meta['streams']):
        raise RuntimeError('Clinamen tutorial requires real stereo capture.')
    overall=volume(path)
    report=[]
    index=0
    for title,rows in CHAPTERS:
        start,end=cues[index][0],cues[index+len(rows)-1][1]
        report.append({'chapter':title,'start':start,'end':end,**volume(path,start,end)})
        index+=len(rows)
    tail=volume(path,max(0,media_duration(path)-OUTRO),media_duration(path))
    tail['chapter']='end card source'
    report.append(tail)
    (diagnostic/'tutorial-audio.json').write_text(json.dumps({'overall':overall,'chapters':report},indent=2)+'\n')
    for item in [overall,*report]:
        if item['mean_dbfs'] is None or item['mean_dbfs'] < -57:
            raise RuntimeError('Missing real app sound: '+item.get('chapter','overall'))
        if item['peak_dbfs'] is None or item['peak_dbfs'] > -.1:
            raise RuntimeError('Possible clipping: '+item.get('chapter','overall'))

class ClinamenTutorial(TutorialTake, ClinamenRecorder):
    version='0.1.1 (15a3c66) instrument tutorial'
    translations=TRANSLATIONS

    # Every sentence maps to one action. Actions and text are verified before
    # recording, and only the English slot is passed to the voice.
    ACTIONS = (
        ('intro','show_square','show_circle','meet'),
        ('near','far','reach_wide','reach_narrow'),
        ('direction','speed','unfreeze','edges','vectors_live'),
        ('recluster','pan_pitch','grid'),
        ('sample_lines','spectral_breath','struck','struck_meet'),
        ('repeat','sync','rhythm_listen'),
        ('plate_amount','plate_path','move_square','plate_material'),
        ('solo','scramble','restore_motion'),
        ('performance','final_change'),
    )
    def scene_actions(self):
        if len(self.ACTIONS)!=len(CHAPTERS):
            raise ValueError('Storyboard/action count mismatch')
        actions=[]
        for (title,rows),names in zip(CHAPTERS,self.ACTIONS):
            if len(rows)!=len(names):raise ValueError('Sentence/action mismatch: '+title)
            for row,name in zip(rows,names):
                action=getattr(self,name,None)
                if not callable(action):raise ValueError('Missing action: '+name)
                actions.append((row[0],name,action))
        return actions

    def prepare_narration(self):
        self.scene_actions()
        synth,credit=standard_synth('en')
        speech=PreparedSpeech(synth,self.diagnostic/'prepared-voice','en')
        speech.prepare_many(en for en,*_ in ROWS)
        self.tutorial_lengths={en:speech.prepare(en) for en,*_ in ROWS}
        (self.diagnostic/'prepared-voice.json').write_text(json.dumps({
            'language':'en','credit':credit,'rows':[{'text':en,'clip':speech.clips[speech_text(en,'en')].name} for en,*_ in ROWS]
        },indent=2,ensure_ascii=False)+'\n')
        self.env['XCURSOR_SIZE']='48'
        os.environ['XCURSOR_SIZE']='48'

    def prepare_files(self):
        self.layout=self.home/'Documents'/'Clinamen-tutorial.json'
        state=make_layout(self.layout)
        state['vol']=.40
        state['settings'].update(reach=160,grid='off',speed=.85,plate=.15)
        state['pads']=state['pads'][:5]
        for p,(x,y) in zip(state['pads'],((.27,.55),(.39,.55),(.76,.19),(.72,.79),(.86,.79))):
            p['x'],p['y']=x,y
        state['pads'][3].update(source='pluck',rate=1.5,ringTime=.5)
        state['pads'][4].update(source='klang',blows=2.2)
        self.pads=state['pads']
        self.layout.write_text(json.dumps(state,indent=2))
        (self.diagnostic/'initial-session.json').write_text(json.dumps(state,indent=2))
        self.sample=self.home/'Music'/'Tutorial texture.wav'
        make_sample(self.sample,'air',2.4,231)

    def prepare_app(self):
        # Base setup uses the release's default fold state to import a session.
        # It leaves the Plate open and Settings still open at the bottom.
        super().prepare_app()
        self.ctrl('plate')
        self.ctrl('settings')
        self.open_card=None
        self.snapshot('tutorial-ready')
        # Preload the original sample through the real native file dialog.
        self.select_pad(0)
        self.card('source')
        self.source('Sample')
        l,r,y=card_geometry(self.geo,'source')
        self.click((l+35,y+28+39+5+22+5+12))
        self.choose(self.sample)
        self.hold(.8)
        self.source('Lines')
        self.card(None)
        self.deselect()

    def start_capture(self):
        self.intro_caption=ROWS[0][0]
        self.intro_seconds=max(5,self.tutorial_lengths[self.intro_caption]+.8)
        g=self.geo
        self.marks={'size':[g.w//2*2,g.h//2*2],'pointer':[],'clicks':[],'focus':[]}
        # Skip TutorialTake's general-storyboard lookup.
        ClinamenRecorder.start_capture(self)

    def perform(self):
        for en,name,action in self.scene_actions()[1:]:
            self.begin(name,en)
            self.hold(.35)
            action()
            self.hold(max(.65,self.tutorial_lengths[en]+.8-(self.elapsed()-self.cues[-1][0])))
            self.end_scene()
        self.cues[-1][1]=self.elapsed()
        # Real sound continues under the end card, with no voice or captions.
        self.hold(OUTRO+1.0)

    def finish(self):
        self.close_capture()
        duration=media_duration(self.raw)
        if [c[2] for c in self.cues]!=[row[0] for row in ROWS] or duration-self.cues[-1][1]<OUTRO:
            raise RuntimeError('Incomplete tutorial or missing outro sound.')
        (self.diagnostic/'tutorial-marks.json').write_text(json.dumps(self.marks))
        validate_audio(self.raw,self.cues,self.diagnostic)
        self.raw.replace(self.diagnostic/'tutorial-source.mkv')
        (self.diagnostic/'tutorial-cues.json').write_text(json.dumps({
            'app':'clinamen-tutorial','source':'native-instrument-tutorial','duration':duration,
            'scenes':self.cues},indent=2,ensure_ascii=False)+'\n')
        print('Complete Clinamen tutorial capture:',self.diagnostic/'tutorial-source.mkv',flush=True)

    def card(self,name):
        if self.open_card==name:return
        if self.open_card:
            self.ctrl(self.open_card)
        self.open_card=name
        if name:
            self.ctrl(name)
            l,r,y=card_geometry(self.geo,name)
            self.focus_rect(l-10,y,r-l+20, min(250,self.geo.ay+self.geo.ah-y))
        self.hold(.25)

    def slide(self,card,offset,fraction,source=False):
        self.card(card)
        p=slider_point(self.geo,card,offset,fraction,source)
        self.focus_rect(p[0]-75,p[1]-10,150,20,2)
        self.click(p)

    def switch(self,card,offset,on):
        self.card(card)
        l,r,y=card_geometry(self.geo,card)
        p=r-(18 if on else 57),y+offset
        self.focus_rect(r-83,p[1]-12,83,24)
        self.click(p)

    def source(self,name):
        self.card('source')
        l,r,y=card_geometry(self.geo,'source')
        i=('Sample','Lines','Spectral','Breath','Pluck','Klang').index(name)
        # SourceButtons::cell widths are proportional to monospace label
        # lengths, plus equal remaining space.
        names=('Sample','Lines','Spectral','Breath','Pluck','Klang')
        widths=[len(n)*6 for n in names]
        extra=(r-l-4-sum(widths))/6
        x=l+2+sum(widths[:i])+i*extra+(widths[i]+extra)/2
        self.click((round(x),y+47))

    def deselect(self):
        self.click(self.geo.point((.035,.035)))

    def anchor(self,i):
        p=self.pads[i]
        return self.geo.point((p['hx'],p['hy']))

    def select_pad(self,i):
        self.deselect()
        self.click(self.anchor(i))

    def move_circle(self,i,p):
        self.deselect()
        self.circle(i,p,dur=1.2)

    def highlight(self,p):
        self.move(p);self.focus_rect(p[0]-24,p[1]-24,48,48,2);self.hold(.6)

    def intro(self):pass  # directly timed by start_capture
    def show_square(self):
        self.highlight(self.anchor(0))
    def show_circle(self):
        p=self.pads[0]
        self.highlight(self.geo.handle((p['hx'],p['hy']),p['ha'],p['hm']))
        self.highlight(self.geo.point((p['x'],p['y'])))
    def meet(self):self.move_circle(0,(.35,.55))
    def near(self):self.move_circle(0,(.38,.55));self.hold(1)
    def far(self):self.move_circle(0,(.07,.28));self.hold(1.3)
    def reach_wide(self):self.slide('motion',59,.83);self.hold(1.5)
    def reach_narrow(self):
        self.slide('motion',59,.43);self.move_circle(0,(.32,.55));self.hold(.7)

    def direction(self):
        self.select_pad(0);self.vector(0,.1,65,1.3)
    def speed(self):self.vector(0,.1,110,1.3)
    def unfreeze(self):self.switch('motion',108,False);self.hold(1)
    def edges(self):
        self.switch('motion',84,False);self.hold(2)
        self.switch('motion',84,True);self.hold(1)
    def vectors_live(self):self.select_pad(1);self.vector(1,2.4,70,1.3)

    def control_button(self,which):
        self.card('control')
        l,r,y=card_geometry(self.geo,'control')
        if which=='reset':p=(l+(r-l)//4,y+69)
        else:
            i={'circles':1,'vectors':3}[which];w=r-l-50
            p=(round(l+50+(i+.5)*w/4),y+109)
        self.click(p)

    def recluster(self):
        self.switch('motion',108,True)
        self.deselect()
        self.control_button('reset')
        for i,p in enumerate(self.pads):
            x,y=cluster(self.geo,i)
            p.update(hx=x,hy=y,x=x,y=y)
        self.card(None)
        # Separate the first square from its travelling circle.
        self.move_circle(0,(.33,.45))
    def pan_pitch(self):
        self.move_circle(0,(.63,.45));self.hold(.7)
        self.move_circle(0,(.63,.29));self.hold(.7)
        self.move_circle(0,(.46,.47))
    def grid(self):
        self.card('settings')
        l,r,y=card_geometry(self.geo,'settings')
        self.controls['grid']=(l+89,y+93)
        self.select_combo('grid',2,4)
        self.move_circle(0,(.48,.33))
        self.select_combo('grid',0,4)
        self.move_circle(0,(.46,.47))

    def sample_lines(self):
        self.select_pad(0)
        self.source('Sample');self.hold(1.3)
        self.source('Lines');self.hold(1.2)
    def spectral_breath(self):
        self.source('Spectral');self.hold(1.2)
        self.source('Breath');self.hold(1.2)
    def struck(self):
        self.source('Pluck');self.hold(1.1)
        self.source('Klang');self.hold(1.1)
    def struck_meet(self):
        self.move_circle(0,(.22,.25));self.hold(.55)
        self.move_circle(0,(.46,.47));self.hold(1.2)
        self.source('Lines')
    def repeat(self):
        self.select_pad(3)
        self.source('Pluck');self.slide('source',166,.44,True)
        self.select_pad(4)
        self.source('Klang');self.slide('source',208,.60,True)
    def sync(self):
        self.select_pad(3);self.switch('source',191,True)
        self.select_pad(4);self.switch('source',233,True)
    def rhythm_listen(self):self.hold(3)

    def plate_amount(self):
        self.select_pad(0)
        self.source('Lines')
        self.slide('plate',38,.08);self.hold(1.1)
        self.slide('plate',38,.80);self.hold(1.2)
    def plate_path(self):
        self.highlight(self.anchor(0))
        self.highlight(self.geo.point((self.pads[0]['x'],self.pads[0]['y'])))
    def move_square(self):
        self.select_pad(0)
        dest=(.23,.69)
        self.drag(self.anchor(0),self.geo.point(dest),1.4)
        self.pads[0].update(hx=dest[0],hy=dest[1]);self.hold(1)
    def plate_material(self):
        self.slide('plate',59,.32)
        self.slide('plate',80,.80);self.hold(1)
        self.slide('plate',101,.80);self.hold(1)
        self.slide('plate',38,.35)

    def solo(self):
        self.switch('motion',108,False)
        self.select_pad(0)
        self.switch('pad',93,True);self.hold(1.5)
        self.switch('pad',93,False)
    def scramble(self):
        self.deselect()
        self.control_button('vectors');self.hold(1)
        self.control_button('circles');self.hold(1)
    def restore_motion(self):
        self.slide('motion',59,.73);self.card(None);self.hold(1.5)
    def performance(self):self.hold(3)
    def final_change(self):
        self.slide('motion',59,.85);self.hold(2)
        self.control_button('vectors');self.hold(3)
        self.card(None);self.deselect()
