"""Slicer common-batch-3: updated folding Samples and Layers cards."""
import json
import shutil
from apps.instrument_take import InstrumentTake
from apps.slicer_current import SlicerRecorder, Geometry as OldGeometry
from apps.slicer import BOXES,NODES
from apps._native import NativeRecorder

class Geometry(OldGeometry):
    names=('samples','layers_card','sampling','sessions','settings')
    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open=dict(samples=True,layers_card=True,sampling=False,sessions=False,settings=True)
        self.compact=self.layout_cards(False,dict.fromkeys(self.open,True))[0]>self.ah

    @staticmethod
    def layout_cards(compact,opened):
        # InspectorPanel::layOut* at common-batch-3 and CardStack::layOut.
        pad,mt,sec=(5,3,5) if compact else (8,5,11)
        row=20 if compact else 22
        big=22 if compact else 24
        out={};top=6
        for card in Geometry.names:
            out[card]=top+15
            if card=='layers_card':out['layers']=top+15
            if not opened[card]:
                top+=36;continue
            y=top+23+mt
            if card=='samples':
                y+=row+mt
                out['load']=y+10;y+=20+sec
                out['region_end']=y+34;y+=62+sec
                out['reverse_on']=y+row/2;y+=row
            elif card=='layers_card':
                y=top+15+row/2+sec+17
                y+=row+mt+row+sec+16
                out['white_lock_x']=y+(18 if compact else 20)/2
                y+=3*(18 if compact else 20)+sec
                out['box_speed']=y+row/2;y+=row+mt
                out['bounce']=out['wrap']=y+row/2;y+=row
            elif card=='sampling':
                out['source']=y+row/2;y+=row+mt
                out['gain']=y+10;y+=21
                out['threshold_off']=y+10;y+=20+mt
                out['make_active']=y+10;y+=20+mt
                out['record']=y+big/2;y+=big
            elif card=='sessions':
                out['save']=out['import']=y+11;y+=46
            else:
                y+=(16 if compact else 17)+20+13+(4 if compact else 6)
                out['grid']=out['scale']=y+row/2
                y+=row+sec+row+mt+row+mt+20+mt+20
            top=y+pad+6
        return top,out

    def controls(self):
        height,ys=self.layout_cards(self.compact,self.open)
        L=self.left;R=self.ex+self.ew-14-(14 if height>self.ah else 0);self.right=R
        xs=dict.fromkeys(self.names,L+12)
        xs.update(load=L+62,region_end=R-4,reverse_on=L+(R-L-10)/2-12,layers=R-26,
                  white_lock_x=R-34,box_speed=L+110,bounce=R-23,wrap=R-65,
                  source=R-25,threshold_off=L+58,gain=L+90,make_active=R-15,
                  record=(L+R)/2,save=R-76,**{'import':R-25},grid=L+85,scale=(L+142+R)/2)
        return {k:(round(xs[k]),round(self.ay+v)) for k,v in ys.items()}

class SlicerTutorial(InstrumentTake,SlicerRecorder):
    app_id='slicer';version='common-batch-3 instrument tutorial';geometry_class=Geometry
    ACTIONS=(
        ('intro','show_mix','show_nodes','show_sample'),
        ('mute_others','move_mix','restore_mix','balance'),
        ('white_one','white_two','white_three'),
        ('black_one','black_two','black_three'),
        ('grey_pitch','grey_spread','grey_grid'),
        ('more_layers','auto','edges','locks'),
        ('region','reverse','capture_output'),
        ('final_white','final_black'),
    )
    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        state['layerCount']=3;state['boxes']=state['boxes'][:3]
        self.layout.write_text(json.dumps(state,indent=2))
        self.nodes=list(NODES);self.boxes=list(BOXES[:3])

    def prepare_app(self):
        # Samples and Layers now fold; settings starts open. The old
        # inspector offsets are not valid for this release.
        self.card('settings',False);self.card('layers_card',False)
        self.card('sessions',True)
        self.ctrl('import');self.choose(self.layout);self.hold(2.5)
        self.card('sessions',False);self.card('layers_card',True)
        self.focus_field();self.key('space');self.hold(1)
        self.snapshot('tutorial-ready')

    def focus_field(self):
        # Only required after an inspector interaction. Avoid making a
        # particular field corner look like a button.
        candidates=[self.geo.point((x,y)) for x in (.10,.25,.40,.55,.70,.85)
                    for y in (.10,.25,.40,.55,.70,.85)]
        occupied=[self.geo.point(p) for p in self.nodes+self.boxes]
        self.click(self.empty_field_point(candidates,occupied,clearance=45))

    def node(self,i,dest):self.field(self.nodes[i],dest);self.nodes[i]=dest
    def box(self,i,dest):self.field(self.boxes[i],dest);self.boxes[i]=dest
    def show_mix(self):self.highlight(self.geo.point(self.boxes[0]))
    def show_nodes(self):
        for p in self.nodes:self.highlight(self.geo.point(p))
    def show_sample(self):self.show('region_end')
    def mute_others(self):self.key('2');self.key('3');self.settle()
    def move_mix(self):
        self.box(0,(.49,.22));self.settle(.7);self.box(0,(.49,.43));self.settle(.8)
    def restore_mix(self):self.key('2');self.key('3');self.settle()
    def balance(self):self.box(0,(.31,.30));self.settle()
    def white_one(self):self.node(0,(.72,.15))
    def white_two(self):self.highlight(self.geo.point(self.nodes[0]));self.settle()
    def white_three(self):self.node(0,(.23,.36));self.settle(1.7)
    def black_one(self):self.node(1,(.25,.84))
    def black_two(self):self.node(1,(.66,.47));self.settle(1.3);self.node(1,(.21,.86));self.settle(1.3)
    def black_three(self):self.node(1,(.50,.69));self.settle(1.3)
    def grey_pitch(self):self.node(2,(.50,.27));self.settle()
    def grey_spread(self):self.node(2,(.12,.27));self.settle();self.node(2,(.73,.27));self.settle()
    def grey_grid(self):
        self.card('layers_card',False);self.card('settings',True)
        self.select_combo('grid',2,4);self.settle()
        self.select_combo('grid',0,4);self.card('settings',False);self.card('layers_card',True)
    def more_layers(self):
        self.select_combo('layers',5,8);self.settle(1.4)
        self.focus_field();self.key('5');self.hold(.8);self.key('5')
    def auto(self):self.key('a');self.settle(2)
    def edges(self):self.ctrl('wrap');self.settle(2);self.ctrl('bounce');self.settle(1.1)
    def locks(self):
        self.focus_field();self.key('a') # stop autonomous movement
        self.ctrl('white_lock_x')
        old=self.nodes[0];self.field(old,(.64,.52));self.nodes[0]=(old[0],.52)
        self.ctrl('white_lock_x')
        self.focus_field();self.key('l');self.settle()
    def region(self):
        self.card('layers_card',False)
        x,y=self.controls['region_end']
        self.drag((x,y),(round(self.geo.left+.66*(self.geo.right-self.geo.left)),y),1.3)
        self.node(0,(.58,.22));self.settle()
    def reverse(self):self.ctrl('reverse_on');self.settle(1.5)
    def capture_output(self):
        self.card('sampling',True);self.ctrl('make_active')
        resampled=NativeRecorder.record_resample(self,5)
        shutil.copy2(resampled,self.diagnostic/'resampled.wav');self.card('sampling',False)
    def final_white(self):self.node(0,(.35,.17));self.settle()
    def final_black(self):
        self.node(1,(.32,.81));self.key('a');self.settle(2)
