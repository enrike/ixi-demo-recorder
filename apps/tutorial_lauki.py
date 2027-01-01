"""Lauki v0.5.0 instrument tutorial. Keep the general take and demo separate."""
import json
import shutil
from apps.instrument_take import InstrumentTake
from apps.tutorial import TutorialLaukiGeometry
from apps.lauki_current import LaukiRecorder
from engine.util import wait_for

class Geometry(TutorialLaukiGeometry):
    def controls(self):
        c=super().controls()
        y=self.cards()[0]['pad'];L,R=self.left,self.right
        P=lambda x,dy:self.panel(x,y+dy)
        c.update(gate=P(L+(R-L)/6,208),loop=P((L+R)/2,208),
                 gap_start=P(L+48,233),gap_end=P(R-68,233),
                 detune_start=P(L+48,254),detune_end=P(R-68,254),
                 lock_pitch=P(R-21,281))
        return c

class LaukiTutorial(InstrumentTake,LaukiRecorder):
    app_id='lauki';version='v0.5.0 instrument tutorial';geometry_class=Geometry
    ACTIONS=(
        ('intro','show_pad','start_composition','show_field'),
        ('loop_toggle','one_shot','restart','independent'),
        ('gate','gate_loop','gate_shape','sweep'),
        ('gap_a','gap_b','gap_listen','gap_change'),
        ('control_drag','space','detune'),
        ('arrange','new_pad','group_lock'),
        ('sample_prepare','sample_capture','sample_play'),
        ('perform_gestures','perform_end'),
    )

    def select_pad(self,name):
        self.select_lauki_pad(name)

    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        pads=dict(zip(self.pos,state['pads']))
        # Three pads share an original short sample; two preconfigured
        # momentary pads provide a controlled sweep, F is empty for resampling.
        pads['G'].update(sample=pads['E']['sample'],name='Glass',loop=False,gate=True)
        pads['E']['loop']=False
        # The resampled sound has already passed through master gain once.
        # Avoid attenuating it another 14 dB. H remains an untouched loop
        # for the final chapter, independent of all earlier toggle gestures.
        pads['F'].update(volumeDb=-4,loop=True,gate=False)
        pads['H'].update(volumeDb=-7,loop=True,gate=False,loopGap=0,muted=False)
        state['global']['masterVolumeDb']=-9
        self.layout.write_text(json.dumps(state,indent=2))

    def prepare_app(self):
        self.card('control',False)
        super().prepare_app() # imports the fixture and starts A
        self.snapshot('tutorial-ready')

    def show_pad(self):self.highlight(self.pad('A'))
    def start_composition(self):self.click_pad('B');self.settle()
    def show_field(self):self.highlight(self.pad('B'))

    def loop_toggle(self):
        self.click_pad('B');self.settle(.7);self.click_pad('B');self.settle()
    def one_shot(self):
        self.select_pad('B');self.ctrl('loop');self.click_pad('B');self.settle(.8)
    def restart(self):
        self.click_pad('B');self.hold(.55);self.click_pad('B');self.settle(.8)
    def independent(self):
        self.select_pad('B');self.ctrl('loop');self.click_pad('B');self.settle()

    def gate(self):
        self.select_pad('E');self.ctrl('gate')
        self.hold_pad('E',.5);self.hold(.45);self.hold_pad('E',1.45)
    def gate_loop(self):
        self.select_pad('E');self.ctrl('loop');self.hold_pad('E',3.3)
    def gate_shape(self):self.highlight(self.pad('E'))
    def sweep(self):self.drag(self.pad('E'),self.pad('G'),1.1);self.settle(.7)

    def set_amount(self,name,fraction):
        a,b=self.controls[name+'_start'],self.controls[name+'_end']
        self.focus_rect(a[0]-40,a[1]-12,b[0]-a[0]+90,24)
        self.click((round(a[0]+(b[0]-a[0])*fraction),a[1]))
    def gap_a(self):
        self.select_pad('A');self.set_amount('gap',.3);self.settle(1.7)
    def gap_b(self):
        self.select_pad('B');self.set_amount('gap',.64);self.settle(1.7)
    def gap_listen(self):self.highlight(self.pad('B'));self.settle(2)
    def gap_change(self):
        self.set_amount('gap',.42);self.settle(1.6)

    def control_drag(self):self.move_pad('A',(-.48,.06))
    def space(self):
        self.move_pad('A',(.05,.06));self.settle(.7);self.move_pad('A',(.05,.36));self.settle()
    def detune(self):
        self.select_pad('A');self.set_amount('detune',.28);self.settle(2)

    def arrange(self):self.highlight(self.pad('A'))
    def new_pad(self):
        dest=(.39,.45)
        self.click(self.geo.pad(dest),3);self.hold(.25)
        self.key('Down');self.key('Return');self.hold(.5)
        self.pos['N']=dest
        self.select_pad('N');self.select_combo('sample',2,4)
        self.click_pad('N');self.settle(1.1)
    def group_lock(self):
        self.select_pad('N')
        self.x('keydown','Shift_L')
        try:self.click_pad('D')
        finally:self.x('keyup','Shift_L')
        dx,dy=-.10,.12
        self.x('keydown','Control_L')
        try:self.drag(self.pad('N'),self.geo.pad((self.pos['N'][0]+dx,self.pos['N'][1]+dy)),1.3)
        finally:self.x('keyup','Control_L')
        for k in ('N','D'):self.pos[k]=(self.pos[k][0]+dx,self.pos[k][1]+dy)
        self.select_pad('N');self.ctrl('lock_pitch')
        self.move_pad('N',(.49,.45));self.settle()

    def sample_prepare(self):
        self.select_pad('F');self.card('sampling',True)
        self.select_combo('source',3,5);self.double_click(self.controls['threshold_off'])
        self.ctrl('into_off')
    def sample_capture(self):
        self.ctrl('record');self.hold(5);self.ctrl('record');self.settle(1)
        resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),'Lauki output sample',15)[-1]
        self.verify_sample_audio(resampled);shutil.copy2(resampled,self.diagnostic/'resampled.wav')
        self.card('sampling',False)
        # With Into selected pad OFF, the native Model arms the recording
        # for the *next pad clicked*. Stop source loops using the transport,
        # not pad clicks, so F is the first pad that receives the new sample.
        self.ctrl('play')
        self.click_pad('F');self.settle(1.2)
        self.snapshot('tutorial-resampled-pad')
    def sample_play(self):
        self.select_pad('F')
        x,y=self.controls['region_end']
        self.drag((x,y),(round(self.geo.left+.68*(self.geo.right-self.geo.left)),y),1.2)
        self.ctrl('reverse');self.settle(1.7)

    def perform_gestures(self):
        # H has not been played or edited by the preceding demonstrations.
        # Starting it cannot accidentally stop an existing loop on A or B.
        self.click_pad('H');self.settle(.8)
        self.hold_pad('E',.8);self.hold_pad('E',1.1)
        self.move_pad('F',(.28,-.38));self.settle()
        self.snapshot('tutorial-final-playing')
    def perform_end(self):
        self.move_pad('H',(-.22,.14));self.settle(2)
