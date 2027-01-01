"""StockSynth v0.3.0 spatial listening, using real pickup and drop gestures."""
import json
from apps.instrument_take import InstrumentTake
from apps.stocksynth_current import StockSynthRecorder, Geometry as OldGeometry
from apps.stocksynth import BOXES

class Geometry(OldGeometry):
    def controls(self):
        c=super().controls()
        c.update(pan_mic_on=self.panel(self.right-19,363),pan_mic_off=self.panel(self.right-57,363))
        return c

class StockSynthTutorial(InstrumentTake,StockSynthRecorder):
    app_id='stocksynth';version='release-0.3.0 instrument tutorial';geometry_class=Geometry
    ACTIONS=(
        ('intro','intro_move','intro_mix','show_field'),
        ('pickup','boundary','near_centre'),
        ('range_show','range_small','range_large','range_mix'),
        ('move_source','source_pitch_pan','source_near','arrange'),
        ('mode_show','loop','stutter','compare'),
        ('normal_pan','relative_pan','stereo_travel'),
        ('automatic','intervene','manual'),
        ('final_path',),
    )
    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        state['settings']['panFromMic']=False
        self.layout.write_text(json.dumps(state,indent=2))
        self.boxes=list(BOXES)
    def glide(self,a,b,duration):
        # The old demo visits using 40 individual move() calls. Do not layer
        # the tutorial easing on each small move (which makes it very slow).
        self.walk_pointer(self.geo.point(a),self.geo.point(b),duration)

    def travel(self,*points):
        self.visit(*points)
    def intro_move(self):self.travel((.24,.47),(.47,.67))
    def intro_mix(self):self.travel((.70,.56));self.settle()
    def show_field(self):self.highlight(self.geo.point(self.mic))
    def pickup(self):self.travel((.57,.54),(.35,.52))
    def boundary(self):self.travel((.20,.50),(.35,.52),(.20,.50))
    def near_centre(self):self.travel((.18,.56),(.27,.53));self.settle()
    def range_show(self):self.show('range_low')
    def range_small(self):self.ctrl('range_low');self.travel((.22,.55));self.settle(1.4)
    def range_large(self):
        self.ctrl('range_high');self.settle(1.5)
    def range_mix(self):self.travel((.48,.53));self.settle()
    def move_source(self):self.move_one(9,(.36,.71));self.settle()
    def move_one(self,i,dest):self.move_box(self.boxes[i],dest,1.2);self.boxes[i]=dest
    def source_pitch_pan(self):
        self.move_one(9,(.52,.71));self.settle(.8);self.move_one(9,(.52,.56));self.settle()
    def source_near(self):
        self.move_one(9,(.49,.62));self.settle()
    def arrange(self):
        self.move_one(5,(.31,.48));self.move_one(10,(.72,.70));self.settle()
    def mode_show(self):self.show('loop')
    def loop(self):self.ctrl('loop');self.settle(1.5)
    def stutter(self):self.ctrl('stutter');self.settle(1.7)
    def compare(self):self.ctrl('loop');self.settle(1.7)
    def normal_pan(self):
        self.ctrl('pan_mic_off');self.travel((.31,.54),(.66,.54))
    def relative_pan(self):
        self.ctrl('pan_mic_on');self.travel((.31,.54));self.settle()
    def stereo_travel(self):self.travel((.66,.54));self.settle(1.1)
    def automatic(self):self.ctrl('auto_on');self.settle(2)
    def intervene(self):
        self.move_one(10,(.74,.47));self.ctrl('range_high');self.settle()
    def manual(self):
        self.ctrl('auto_off');self.ctrl('centre');self.mic=(.5,.5);self.settle()
    def final_path(self):
        self.travel((.26,.55),(.68,.57),(.49,.53));self.settle(2)
