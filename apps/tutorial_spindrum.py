"""SpinDrum release-0.4.0: independent turns and phase, native gestures."""
import json
import shutil
from apps.instrument_take import InstrumentTake
from apps.spindrum_v03 import SpinDrumRecorder,Geometry as OldGeometry
from apps.spindrum import A,B,C,D
from apps._native import NativeRecorder
from engine.util import wait_for

class Geometry(OldGeometry):
    def controls(self):
        c=super().controls();L,R=self.left,self.right
        P=lambda x,y:(round(x),round(self.ay+y))
        c.update(tempo=P(L+95,443),volume=P(L+100,133),sample=P(R-25,251),threshold_off=c.get('threshold'))
        if c['threshold_off'] is None:del c['threshold_off']
        return c

class SpinDrumTutorial(InstrumentTake,SpinDrumRecorder):
    app_id='spindrum';version='release-0.4.0 instrument tutorial';geometry_class=Geometry
    ACTIONS=(
        ('intro','show_hit','show_rotation','show_turn'),
        ('create_three','create_four','polyrhythm'),
        ('tempo','turn_length','change_turn','create_seven'),
        ('hold_rotation','release_phase','restart_pair','phase_listen'),
        ('show_position','move_spin','volume','balance'),
        ('mute_spin','unmute_spin','region'),
        ('capture_prepare','capture_new','nested'),
        ('vary_turn','final_phase'),
    )
    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        # A single slow spin demonstrates the trigger mark. Replace it with
        # a new three-square spin in the creation chapter.
        state['spins']=[dict(state['current'],squares=1,x=D[0],y=D[1],turnBeats=2,phase=.98,offset=0)]
        state['settings']['masterVolumeDb']=-9
        self.layout.write_text(json.dumps(state,indent=2))
        self.a=A;self.b=B

    def show_hit(self):
        p=self.geo.point(D);self.highlight((p[0],p[1]-35))
    def show_rotation(self):self.highlight(self.geo.point(D))
    def show_turn(self):self.show('turn')
    def create_three(self):
        self.create(3,A);self.turn(4);self.settle(.7)
        self.select(D);self.key('Delete');self.deselect()
    def create_four(self):
        self.deselect();self.load_sound('metal');self.create(4,B);self.turn(4);self.settle()
    def polyrhythm(self):self.settle(2)
    def tempo(self):
        self.show('tempo')
        self.click(self.controls['tempo']);self.settle(1.3)
    def turn_length(self):
        self.select(self.a);self.show('turn')
    def change_turn(self):
        self.select(self.b);self.turn(5);self.settle(1.7)
    def create_seven(self):
        self.deselect();self.load_sound('crackle');self.create(7,C);self.turn(7);self.settle(2)
    def hold_rotation(self):self.hold_spin(self.a,1.15)
    def release_phase(self):self.settle(2)
    def restart_pair(self):
        self.deselect();self.select(self.a)
        self.x('keydown','Shift_L')
        try:self.select(self.b)
        finally:self.x('keyup','Shift_L')
        self.key('q');self.settle(1.5)
    def phase_listen(self):self.highlight(self.geo.point(C))
    def show_position(self):self.deselect();self.select(self.a);self.highlight(self.geo.point(self.a))
    def move_spin(self):
        p=(.44,.41);self.drag(self.geo.point(self.a),self.geo.point(p),1.3);self.a=p;self.settle(.8)
        p=(.44,.60);self.drag(self.geo.point(self.a),self.geo.point(p),1.3);self.a=p;self.settle()
    def volume(self):
        self.select(self.a);self.show('volume')
        for _ in range(3):self.key('a')
        self.settle()
    def balance(self):
        self.deselect();self.select(self.b)
        for _ in range(4):self.key('w')
        self.settle()
    def mute_spin(self):self.deselect();self.select(C);self.key('z');self.settle(1.4)
    def unmute_spin(self):self.key('z');self.settle(1.4)
    def region(self):
        self.select(C)
        x,y=self.controls['region_end']
        self.drag((x,y),(round(self.geo.left+.74*(self.geo.right-self.geo.left)),y),1.3)
        self.ctrl('reverse_on');self.settle(1.5)
    def capture_prepare(self):
        self.deselect();self.card('sampling',True)
        self.select_combo('source',3,5);self.double_click(self.controls['threshold_off'])
    def capture_new(self):
        self.ctrl('record');self.hold(5);self.ctrl('record');self.hold(1)
        resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),'SpinDrum output sample',15)[-1]
        self.verify_sample_audio(resampled);shutil.copy2(resampled,self.diagnostic/'resampled.wav')
        self.card('sampling',False)
        self.deselect();self.create(2,D);self.select(D);self.select_combo('sample',3,4);self.turn(6);self.settle(1.4)
    def nested(self):
        self.deselect();self.select(self.b);self.key('z');self.settle(1.5)
        self.key('z')
    def vary_turn(self):self.deselect();self.select(D);self.turn(4);self.settle(1.5)
    def final_phase(self):self.hold_spin(self.a,1.2);self.settle(2);self.deselect()
