"""GrainBox item-menu: all ten native controls and independent spaces."""
import shutil
from apps.instrument_take import InstrumentTake
from apps.grainbox_current import GrainBoxRecorder

class GrainBoxTutorial(InstrumentTake,GrainBoxRecorder):
    app_id='grainbox';version='item-menu instrument tutorial'
    ACTIONS=(
        ('intro','grain_marks','show_boxes','show_waveform'),
        ('blue_one','blue_two','blue_travel'),
        ('orange_show','duration','sparse','dense'),
        ('red_show','original_rate','reverse_rate','grid'),
        ('pale_show','pale_blue','other_variation'),
        ('yellow','green','reverb_shape','reverb_contrast'),
        ('enable_b','mix_spaces','tab','toggle_b'),
        ('resample','granulate_new','listen_new'),
        ('position_cloud','density_cloud'),
    )

    def move_control(self,i,dest,space=0):
        self.focus_rect(*self._focus(space,i))
        self.box(space,i,dest,1.4)
    def _focus(self,space,i):
        p=self.geo.point(space,self.positions[space][i])
        return (p[0]-17,p[1]-17,34,34,2)
    def grain_marks(self):self.highlight(self.geo.point(0,self.positions[0][4]))
    def show_boxes(self):
        for i in (0,2,4):self.highlight(self.geo.point(0,self.positions[0][i]))
    def show_waveform(self):self.show('region_end')
    def blue_one(self):self.move_control(4,(.25,.28));self.settle()
    def blue_two(self):self.move_control(4,(.76,.28));self.settle(1.4)
    def blue_travel(self):self.move_control(4,(.54,.28));self.settle()
    def orange_show(self):self.highlight(self.geo.point(0,self.positions[0][0]))
    def duration(self):
        self.move_control(0,(.25,.55));self.settle();self.move_control(0,(.75,.55));self.settle()
    def sparse(self):self.move_control(0,(.27,.20));self.settle(1.7)
    def dense(self):self.move_control(0,(.66,.79));self.settle(1.7)
    def red_show(self):self.highlight(self.geo.point(0,self.positions[0][2]))
    def original_rate(self):
        self.move_control(2,(.34,.75));self.settle(.8)
    def reverse_rate(self):
        self.move_control(2,(.34,.61));self.settle(1.1)
        self.move_control(2,(.34,.28));self.settle(1.3)
    def grid(self):
        self.ctrl('space_a');self.select_combo('grid',3,4)
        # Quantization can move the red box; its exact grid location depends
        # on the app. At rate -1 (y=.25), harmonic quantization is exact.
        self.move_control(2,(.34,.25));self.settle()
        self.select_combo('grid',0,4)
    def pale_show(self):
        for i in (1,3,5):self.highlight(self.geo.point(0,self.positions[0][i]))
    def pale_blue(self):
        self.move_control(5,(.55,.34));self.settle()
        self.move_control(5,(.55,.68));self.settle()
    def other_variation(self):
        self.move_control(1,(.19,.80));self.settle()
        self.move_control(3,(.25,.56));self.settle()
    def yellow(self):
        self.move_control(6,(.89,.40));self.settle()
        self.move_control(6,(.89,.53));self.settle()
    def green(self):self.move_control(7,(.82,.64));self.settle(1.3)
    def reverb_shape(self):
        self.move_control(8,(.44,.33));self.settle()
        self.move_control(9,(.60,.36));self.settle(1.4)
    def reverb_contrast(self):
        self.move_control(7,(.82,.08));self.settle(1.3)
        self.move_control(7,(.82,.48));self.settle(1.3)
    def background_point(self,space):
        candidates=[self.geo.point(space,(x,y)) for x in (.12,.28,.44,.60,.76,.88)
                    for y in (.12,.28,.44,.60,.76,.88)]
        occupied=[self.geo.point(space,p) for p in self.positions[space]]
        # 14 px boxes; allowance for grid snapping and pointer margin.
        return self.empty_field_point(candidates,occupied,clearance=36)

    def enable_b(self):
        # B starts off; double-click the empty background, a native action.
        self.double_click(self.background_point(1));self.ctrl('space_b');self.settle()
    def mix_spaces(self):
        self.move_control(0,(.42,.37),0);self.settle()
        self.move_control(0,(.56,.74),1);self.settle(1.4)
    def tab(self):
        self.ctrl('space_b');self.click(self.background_point(1))
        self.key('Tab');self.hold(.6);self.key('Tab')
    def toggle_b(self):
        self.double_click(self.background_point(1));self.settle()
        self.double_click(self.background_point(1));self.settle()
    def resample(self):
        self.ctrl('space_b');self.move_control(6,(.68,.27),1)
        self.card('sampling',True)
        resampled=self.record_resample(5)
        shutil.copy2(resampled,self.diagnostic/'resampled.wav');self.card('sampling',False)
    def granulate_new(self):
        self.double_click(self.background_point(0))
        self.move_control(4,(.70,.28),1);self.settle()
        self.move_control(0,(.34,.62),1);self.settle(1.2)
    def listen_new(self):self.move_control(2,(.34,.59),1);self.settle(1.5)
    def position_cloud(self):
        self.double_click(self.background_point(0))
        self.move_control(4,(.46,.28),0);self.settle()
    def density_cloud(self):
        self.move_control(0,(.48,.76),1);self.settle(2)
