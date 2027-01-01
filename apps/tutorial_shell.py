"""SHELL native eight-buffer tutorial; current grouped Shape inspector, without Scenes."""
import json
from apps._native import PanelGeometry, FoldingCards, make_library, sample_refs
from apps.instrument_take import InstrumentTake
from engine.recorder import Recorder
from engine.util import sleep

POSITIONS=((.20,.38),(.37,.63),(.54,.42),(.76,.65),(.82,.31),(.37,.21),(.65,.19),(.88,.49))
BEATS=(2,3,2,4,2,3,2,4)

class Geometry(PanelGeometry):
    panel_height=0
    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open=dict(shape=True,sessions=False,settings=False)
        self.u=self.ah/600
    def cards(self,iw):
        # InspectorContent::laySampling, grouped layShape and laySessions.
        bw=(iw-21)//8
        shape_h=28+bw+8+56+21+23+24+24+27+21+23+24+24+27+20+11+62+4+16+24+8
        tops={'sampling':6,'shape':6+147+6}
        tops['sessions']=tops['shape']+(shape_h if self.open['shape'] else 30)+6
        tops['settings']=tops['sessions']+(82 if self.open['sessions'] else 30)+6
        return tops,bw
    def controls(self):
        L,R=self.left,self.ex+self.ew-18
        tops,bw=self.cards(R-L)
        if tops['settings']+36>self.ah:
            R-=8;tops,bw=self.cards(R-L)
        P=self.panel; iw=R-L
        c={name:P(L+6,y+15) for name,y in tops.items() if name!='sampling'}
        c.update(source=P(R-25,45),sampling=P(L+(iw-126)/2,98),
                 overdub=P(R-85,98),
                 play=(self.ex+self.ew-14-276-542-8-39,self.ey+22),
                 import_session=P(R-25,tops['sessions']+39))
        y=tops['shape']+28
        for i in range(8):c['shape'+str(i)]=P(L+i*(bw+3)+bw/2,y+(bw+2)/2)
        y+=bw+8
        # The new card starts with Mute / Isolate / Protect, then loop modes.
        c.update(protect=P(R-(iw-12)/6,y+12),
                 loop_way=P(L+iw/4,y+28+12),loop_start=P(L+3*iw/4,y+28+12))
        y+=56+21+23
        c.update(fill=P(L+81,y+12),random_fill=P((L+106+R)/2,y+12))
        y+=24+24+27
        # Point Voices section: two value rows, Chance and Rotation.
        c.update(chance=P(L+85,y+10))
        y+=21+23+24+24
        c.update(edit_paths=P(L+iw/4,y+12),clear_move=P(L+3*iw/4,y+12))
        y+=27
        c.update(speed=P(L+100,y+10),waveform=P(L+iw/2,y+20+11+31))
        return c
    def point(self,p):
        inset=.25*32*self.u*1.15
        return (round(self.ax+inset+p[0]*(self.aw-2*inset)),
                round(self.ay+inset+(1-p[1])*(self.ah-2*inset)))
    @property
    def bar_left(self):return (self.aw-222*self.u)/2
    def slot(self,i,beats):
        return (round(self.ax+self.bar_left+(68+20*i+6.5)*self.u),
                round(self.ay+(35+10*(beats-1)+6.5)*self.u))
    def bpm(self):return (round(self.ax+self.bar_left+30*self.u),round(self.ay+39*self.u))
    def unit(self,bar):
        # FieldComponent::unitArea uses unscaled text widths, then scales Y.
        return (round(self.ax+self.bar_left+(44 if bar else 14)),
                round(self.ay+57*self.u))
    def quad(self,p):
        size=min(320,200*self.u);y=36
        room=self.bar_left-46-14
        if room<size:
            if room>=150:size=room
            else:y=max(36,165*self.u)
        return (round(self.ax+46+8+p[0]*(size-16)),
                round(self.ay+y+14+8+p[1]*(size-16)))

class ShellTutorial(InstrumentTake,FoldingCards,Recorder):
    app_id='shell';app_name='Shell';version='0.1.0 grouped Shape, without Scenes';geometry_class=Geometry
    min_height=865
    ACTIONS=(
        ('intro','show_shape','show_buffer'),
        ('pan','pitch','volume','listen'),
        ('select_points','add_point','move_point','second_point'),
        ('point_volume','remove_point','point_chance','point_fill'),
        ('loop_direction','loop_sync','loop_free'),
        ('record_path','path_listen','path_controls'),
        ('show_sequence','extend_slot','toggle_slot','tempo','sequence_units'),
        ('protect','output_source','show_overdub','sample','stop_sample'),
        ('new_loop','final_mix'),
    )
    def prepare_files(self):
        files=make_library(self.work/'sounds',[
            ('Pulse','pulse',2.2),('Bell','bell',2.8),('Air','air',3.3),
            ('Metal','granular-metal',3.1)])
        refs=sample_refs(files)
        self.layout=self.work/'shell-tutorial.json'
        self.pos=list(POSITIONS)
        shapes=[]
        for i,(x,y) in enumerate(self.pos):
            shapes.append(dict(x=x,y=y,volume=(.75,.65,.55,.47,.42,.46,.58,.48)[i],
                fill='#00000000',rotation=0,detune=0,moveSpeed=1,mute=False,
                reverse=False,lock=i<5,regionStart=0,regionEnd=1,points=[None]*4,
                buffer=refs[i%4] if i<6 else None))
        state=dict(app='Shell',version=1,pointsAcross='sound',shapes=shapes,selected=[],shown=0,
            sequence=[dict(beats=b,on=True) for b in BEATS],
            settings=dict(masterVolumeDb=-9,bpm=110,syncToHost=False,pitchMin=-12,
                          pitchMax=12,pitchGrid='off',pitchOn=True,limiter=True,
                          smoothLoops=True,backgroundColor='#ffffff',guides=True,sequenceVisible=True))
        self.layout.write_text(json.dumps(state,indent=2))
    def prepare_app(self):
        # Folding before the camera starts avoids presenting unrelated controls.
        self.card('shape',False)
        self.card('sessions',True)
        self.snapshot('00-import-controls')
        self.ctrl('import_session');self.choose(self.layout);sleep(3)
        self.card('sessions',False);self.card('shape',True)
        self.ctrl('play');sleep(2)
        self.snapshot('00-playing')
    def shape(self,i):return self.geo.point(self.pos[i])
    def select(self,i):self.ctrl('shape'+str(i))
    def move_shape(self,i,p):
        self.drag(self.shape(i),self.geo.point(p),1.3);self.pos[i]=p;self.settle()
    def show_shape(self):self.select(0);self.highlight(self.shape(0))
    def show_buffer(self):self.show('waveform')
    def pan(self):self.move_shape(0,(.43,.38))
    def pitch(self):self.move_shape(0,(.43,.52))
    def volume(self):
        self.move(self.shape(0));self.x('click','--repeat',3,5);self.settle()
    def listen(self):self.settle(1.5)
    def select_points(self):self.select(1);self.highlight(self.geo.quad((0,.5)))
    # Shape 2 holds the 2.8 s Bell at 110 BPM; its six-beat ruler has
    # whole-beat positions at x = 1/6, 2/6 and 4/6, avoiding snap drift.
    def add_point(self):self.drag(self.geo.quad((0,.5)),self.geo.quad((1/3,.5)),1.3);self.settle()
    def move_point(self):self.drag(self.geo.quad((1/3,.5)),self.geo.quad((2/3,.23)),1.4);self.settle()
    def second_point(self):self.drag(self.geo.quad((0,.5)),self.geo.quad((1/6,.75)),1.3);self.settle()
    def point_volume(self):
        self.move(self.geo.quad((2/3,.23)));self.x('click','--repeat',4,5);self.settle()
    def remove_point(self):self.drag(self.geo.quad((1/6,.75)),self.geo.quad((0,.5)),1.4);self.settle()
    def point_chance(self):
        self.ctrl('chance');self.settle(2)
    def point_fill(self):
        self.ctrl('random_fill');self.settle(1.7)
        self.click(self.controls['fill'],3);self.settle()
    def loop_direction(self):
        self.select(3)
        self.ctrl('loop_way');self.settle()
        self.ctrl('loop_way');self.settle()
        self.ctrl('loop_way')
    def loop_sync(self):
        self.ctrl('loop_start');self.settle()
        self.ctrl('loop_start');self.settle()
    def loop_free(self):
        self.ctrl('loop_start');self.settle()
    def record_path(self):
        self.select(2);a=self.shape(2);b=self.geo.point((.68,.54));c=self.geo.point((.58,.36))
        self.move(a);self.x('keydown','Control_L')
        try:
            self.x('mousedown',1)
            try:
                self.walk_pointer(a,b,1.5);self.walk_pointer(b,c,1.5);self.walk_pointer(c,a,1.3)
            finally:self.x('mouseup',1)
        finally:self.x('keyup','Control_L')
    def path_listen(self):self.settle(2)
    def path_controls(self):self.show('speed');self.show('clear_move')
    def show_sequence(self):
        self.key('Escape');self.highlight(self.geo.slot(0,BEATS[0]))
    def extend_slot(self):self.drag(self.geo.slot(0,2),self.geo.slot(0,4),1.5)
    def toggle_slot(self):self.click(self.geo.slot(1,BEATS[1]),3)
    def tempo(self):
        x,y=self.geo.bpm();self.drag((x,y),(x,y-22),1.2)
    def sequence_units(self):
        self.click(self.geo.unit(True));self.hold(1)
        self.click(self.geo.unit(False))
    def protect(self):
        self.select(0);self.show('protect')
        self.select(5);self.ctrl('protect')
    def output_source(self):self.select_combo('source',3,5)
    def show_overdub(self):self.show('overdub')
    def sample(self):
        self.ctrl('sampling');self.hold(5)
    def stop_sample(self):self.ctrl('sampling');self.settle(2);self.snapshot('tutorial-resampled')
    def new_loop(self):self.move_shape(6,(.73,.27))
    def final_mix(self):self.move_shape(3,(.70,.57));self.settle(2)
