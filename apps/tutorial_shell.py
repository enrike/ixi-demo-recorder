"""WIRESAMPLER native eight-buffer tutorial; current grouped Shape inspector, without Scenes."""
import json
import sys
from pathlib import Path
from engine.jack_file_input import NAME as INPUT_CLIENT
from engine.util import run, output, wait_for
from apps._native import PanelGeometry, FoldingCards
from apps.instrument_take import InstrumentTake
from engine.recorder import Recorder
from engine.util import sleep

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
        c.update(chance=P(L+85,y+10),rotation=P(L+100,y+21+10),
                 reset_points=P(L+iw/4,y+21+23+12))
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
    app_id='wiresampler';app_name='WireSampler';version='0.1.0 grouped Shape, without Scenes';geometry_class=Geometry
    min_height=865
    native_window_pattern='^[Ww][Ii][Rr][Ee] ?[Ss][Aa][Mm][Pp][Ll][Ee][Rr]$'
    def matches_native_client(self,port):
        client=''.join(c for c in port.split(':')[0].lower() if c.isalnum())
        return client.startswith('wiresampler')

    ACTIONS=(
        ('intro','input_source','record_input','stop_input','show_shape','show_buffer'),
        ('pan','pitch','volume','listen'),
        ('select_points','add_point','move_point','second_point'),
        ('point_volume','remove_point','point_chance','point_fill'),
        ('loop_direction','loop_sync','loop_free'),
        ('record_path','path_listen','enable_path_edit','edit_path','path_controls'),
        ('show_sequence','extend_slot','toggle_slot','tempo','sequence_units'),
        ('protect','output_source','show_overdub','sample','stop_sample'),
        ('new_loop','final_mix'),
    )
    def prepare_files(self):
        # The supplied session refers to recordings on the owner's machine.
        # Do not fake those links: fill its existing shapes with native live
        # input, keeping the original JSON and audio entirely unchanged.
        state=json.loads(self.session_path.read_text(encoding='utf-8'))
        if (str(state.get('app','')).replace(' ','').casefold() not in ('shell','wiresampler') or len(state.get('shapes',[]))!=8
                or len(state.get('sequence',[]))!=8):
            raise ValueError('Expected a native eight-buffer WIRESAMPLER or legacy SHELL session.')
        # Migrate the temporary import only; retain a new session marker.
        if state['app'].casefold()=='shell':
            native=getattr(self,'binary',Path('WireSampler')).name
            state['app']=native if native.replace(' ','').casefold()=='wiresampler' else 'WireSampler'
        self.pos=[(float(s['x']),float(s['y'])) for s in state['shapes']]
        self.beats=[int(s['beats']) for s in state['sequence']]
        if not all(s['on'] for s in state['sequence']):
            raise ValueError('Tutorial expects eight enabled slots in the supplied session.')
        if any(not 1<=b<=12 for b in self.beats):
            raise ValueError('Invalid sample slot lengths.')
        self.bpm_value=float(state['settings']['bpm'])
        if not 30<=self.bpm_value<=300:raise ValueError('Invalid session tempo.')
        self.input_seconds=sum(self.beats)*60/self.bpm_value
        for shape in state['shapes']:
            shape.update(buffer=None,lock=False,mute=False)
        # Work in the isolated standalone clock. Give the layered mix modest
        # headroom without changing the saved arrangement or pitch settings.
        state['settings'].update(syncToHost=False,masterVolumeDb=-6,limiter=True,sequenceVisible=True)
        state['selected']=[];state['shown']=0
        self.layout=self.work/'wiresampler-tutorial.json'
        self.layout.write_text(json.dumps(state,indent=2,ensure_ascii=False))
        self.gate=self.work/'shell-input-playing'
    def connect_input(self):
        cmd=[sys.executable,str(Path(__file__).resolve().parents[1]/'engine'/'jack_file_input.py'),str(self.input_audio),str(self.gate)]
        if self.input_start is not None:cmd+=['--start',str(self.input_start)]
        self.input_player=self.proc('shell-input',*cmd)
        def ports_ready():
            if self.input_player.poll() is not None:raise RuntimeError('JACK file player failed; see shell-input.log.')
            ports=self.port_lists()
            sources=sorted(n for n,v in ports.items() if n.startswith(INPUT_CLIENT+':') and 'output' in v)
            dests=sorted(n for n,v in ports.items() if self.matches_native_client(n)
                         and not n.startswith(INPUT_CLIENT+':') and 'input' in v)
            return (sources,dests) if len(sources)==2 and dests else None
        sources,dests=wait_for(ports_ready,'WIRESAMPLER JACK input ports',15)
        # Only the actual app receives the guitar; never connect the player to
        # the video recorder or speakers. The recorder captures WireSampler output.
        for src,dst in zip(sources,dests):run('jack_connect',src,dst)
        (self.diagnostic/'shell-input-routing.json').write_text(json.dumps(
            {'audio':str(self.input_audio),'session':str(self.session_path),'connections':list(zip(sources,dests))},indent=2))
    def prepare_app(self):
        # Folding before the camera starts avoids presenting unrelated controls.
        self.card('shape',False)
        self.card('sessions',True)
        self.snapshot('00-import-controls')
        self.ctrl('import_session');self.choose(self.layout);sleep(3)
        self.card('sessions',False);self.card('shape',True)
        self.ctrl('play');sleep(2)
        self.connect_input()
        self.snapshot('00-playing')
    def shape(self,i):return self.geo.point(self.pos[i])
    def select(self,i):self.ctrl('shape'+str(i))
    def move_shape(self,i,p):
        self.drag(self.shape(i),self.geo.point(p),1.3);self.pos[i]=p;self.settle()
    def input_source(self):
        self.select_combo('source',0,5)
        self.click(self.geo.unit(False)) # demonstrate in beats instead of the session's long bars
    def record_input(self):
        self.gate.touch();self.hold(.3);self.ctrl('sampling')
        self.hold(self.input_seconds+60/self.bpm_value+.15)
        if self.input_player.poll() is not None:raise RuntimeError('Guitar input stopped unexpectedly.')
    def stop_input(self):
        self.ctrl('sampling');self.gate.unlink(missing_ok=True);self.settle(1.5)
        self.snapshot('native-input-filled')
    def show_shape(self):self.select(0);self.highlight(self.shape(0))
    def show_buffer(self):self.show('waveform')
    def pan(self):self.move_shape(0,(.13,self.pos[0][1]))
    def pitch(self):self.move_shape(0,(.13,.47))
    def volume(self):
        self.move(self.shape(0));self.x('click','--repeat',3,5);self.settle()
    def listen(self):self.settle(1.5)
    def select_points(self):
        self.select(1);self.ctrl('reset_points');self.double_click(self.controls['rotation'])
        self.highlight(self.geo.quad((0,.5)))
    # Shape 2 receives the 4-beat slot in the supplied session.
    def add_point(self):self.drag(self.geo.quad((0,.5)),self.geo.quad((.25,.5)),1.3);self.settle()
    def move_point(self):self.drag(self.geo.quad((.25,.5)),self.geo.quad((.75,.23)),1.4);self.settle()
    def second_point(self):self.drag(self.geo.quad((0,.5)),self.geo.quad((.25,.75)),1.3);self.settle()
    def point_volume(self):
        self.move(self.geo.quad((.75,.23)));self.x('click','--repeat',4,5);self.settle()
    def remove_point(self):self.drag(self.geo.quad((.25,.75)),self.geo.quad((0,.5)),1.4);self.settle()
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
        # Keep the trajectory clear of the points editor at the top left.
        self.select(2);a=self.shape(2);b=self.geo.point((.66,.72));c=self.geo.point((.69,.49))
        # The first recorded sample is the solid start handle, independent
        # of how the native path simplifier chooses the other handles.
        self.path_start=a
        self.move(a);self.x('keydown','Control_L')
        try:
            self.x('mousedown',1)
            try:
                self.walk_pointer(a,b,1.5);self.walk_pointer(b,c,1.5);self.walk_pointer(c,a,1.3)
            finally:self.x('mouseup',1)
        finally:self.x('keyup','Control_L')
    def path_listen(self):self.settle(2)
    def enable_path_edit(self):
        self.ctrl('edit_paths');self.hold(.7)
        self.highlight(self.path_start)
        self.snapshot('recorded-path-handles')
    def edit_path(self):
        self.drag(self.path_start,self.geo.point((.53,.73)),1.6)
        self.settle(2)
        self.snapshot('edited-recorded-path')
        self.ctrl('edit_paths');self.hold(.5)
    def path_controls(self):self.show('speed');self.show('clear_move')
    def show_sequence(self):
        self.key('Escape');self.highlight(self.geo.slot(0,self.beats[0]))
    def extend_slot(self):self.drag(self.geo.slot(0,self.beats[0]),self.geo.slot(0,min(self.beats[0]+2,12)),1.5)
    def toggle_slot(self):self.click(self.geo.slot(1,self.beats[1]),3)
    def tempo(self):
        x,y=self.geo.bpm();self.drag((x,y),(x,y-22),1.2)
    def sequence_units(self):
        self.click(self.geo.unit(True));self.hold(1)
        self.click(self.geo.unit(False))
    def protect(self):
        # Keep six of the guitar loops, leaving only 7 and 8 available for output resampling.
        self.select(0);self.ctrl('protect')
        for i in range(1,6):
            self.select(i);self.ctrl('protect')
    def output_source(self):self.select_combo('source',3,5)
    def show_overdub(self):self.show('overdub')
    def sample(self):
        self.ctrl('sampling');self.hold(5)
    def stop_sample(self):self.ctrl('sampling');self.settle(2);self.snapshot('tutorial-resampled')
    def new_loop(self):self.move_shape(6,(.78,.53))
    def final_mix(self):self.move_shape(3,(.37,.19));self.settle(2)
