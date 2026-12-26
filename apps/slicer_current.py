"""Updated Slicer main source (0.4.2 development, CMake still 0.4.1).
Keep the release profile intact; use the actual native app and common capture.
"""
import json
from engine.captions import INTRO, FORMATS, DOWNLOAD
from engine.util import sleep, wait_for
from .slicer import SlicerRecorder as LegacyRecorder, Geometry as OldGeometry, BOXES, NODES, TRANSLATIONS as OLD_TRANSLATIONS, TITLE, DESCRIPTION, self_test as test_old
from ._native import NativeRecorder, FoldingCards

LOOPS = "Each horizontal layer loops a different slice of the same sound."
GRID = "The pitch grid can tune the layers to scales or harmonic series."
RESAMPLE = "Sample Slicer's own output; Gain sets the recording level and the new sound becomes active."
FIELD = "One sound, transformed into a shifting landscape of loops."
TRANSLATIONS = dict(OLD_TRANSLATIONS)
TRANSLATIONS.update({
 LOOPS:["Cada capa horizontal reproduce en bucle un fragmento diferente del mismo sonido.","Hvert lárétt lag endurtekur aðra sneið úr sama hljóði.","Geruza horizontal bakoitzak soinu beraren beste zati bat erreproduzitzen du begiztan."],
 GRID:["La rejilla tonal permite afinar las capas según escalas o series armónicas.","Tónhæðarnetið getur stillt lögin eftir tónstigum eða yfirtónaröðum.","Tonu-altueraren sareak geruzak eskalen edo serie harmonikoen arabera afinatzea ahalbidetzen du."],
 RESAMPLE:["Remuestrea la salida de Slicer: Gain ajusta el nivel de grabación y el nuevo sonido se activa.","Endursamplaðu úttak Slicer; Gain stillir upptökustyrkinn og nýja hljóðið verður virkt.","Berriz lagindu Slicerren irteera; Gain kontrolak grabazio-maila ezartzen du eta soinu berria aktibo bihurtzen da."],
 FIELD:["Un solo sonido, transformado en un paisaje cambiante de bucles.","Eitt hljóð, umbreytt í síbreytilegt landslag lykkja.","Soinu bakarra, begizten paisaia aldakor bihurtuta."],
})

class Geometry(OldGeometry):
    def __init__(self,x,y,w,h):
        self.x=x;self.y=y;self.w=w;self.h=h
        self.ex=x+4;self.ey=y+30;self.ew=w-8;self.eh=h-34
        self.pw=max(290,min(350,int(self.ew*.24)));self.aw=self.ew-self.pw;self.ah=self.eh-44
        self.ax=self.ex;self.ay=self.ey+44
        self.left=self.ex+self.aw+1+14
        self.open={'sampling':False,'sessions':False,'settings':True}
        self.compact=self.layout(False,dict.fromkeys(self.open,True))[0]>self.ah

    @staticmethod
    def layout(compact,opened):
        # InspectorPanel::layout() and heightAllOpen() in current main.
        pad,mt,sec,gap=(5,3,5,5) if compact else (8,5,11,6)
        row=combo=btn=20 if compact else 22
        big=22 if compact else 24
        y=6+pad+16+mt+combo+mt
        c={'load':y+10}
        y+=20+sec;c['region_end']=y+34
        y+=62+sec;c['reverse_on']=y+row/2
        y+=row+pad+gap+pad;c['layers']=y+row/2
        y+=row+sec+17+btn+mt+btn+sec+16+3*(18 if compact else 20)+sec+row+mt+row+pad+gap+pad
        c['sampling']=y+8;y+=16
        if opened['sampling']:
            y+=mt;c['source']=y+combo/2
            y+=combo+mt;c['gain']=y+10
            y+=20+1;c['threshold_off']=y+10
            y+=20+mt;c['make_active']=y+10
            y+=20+mt;c['record']=y+big/2;y+=big
        y+=pad+gap+pad;c['sessions']=y+8;y+=16
        if opened['sessions']:
            y+=mt;c['session']=c['save']=c['import']=y+11;y+=46
        y+=pad+gap+pad;c['settings']=y+8;y+=16
        if opened['settings']:
            y+=mt+(16 if compact else 17)+20+13+(4 if compact else 6)
            c['grid']=c['scale']=y+row/2
            y+=row+sec+row+mt+row+mt+20
        return y+pad+6,c

    def controls(self):
        height,ys=self.layout(self.compact,self.open)
        L=self.left;R=self.ex+self.ew-14-(14 if height>self.ah else 0);self.right=R
        xs={'load':L+62,'region_end':R-4,'reverse_on':L+(R-L-10)/2-12,'layers':R-26,
            'sampling':L+40,'sessions':L+40,'settings':L+40,'source':R-25,
            'threshold_off':L+58,'gain':L+90,'make_active':R-15,'record':(L+R)/2,
            'session':L+95,'save':R-76,'import':R-25,'grid':L+85,'scale':(L+142+R)/2}
        c={k:(round(xs[k]),round(self.ay+v)) for k,v in ys.items()}
        # 1280 px editor: Full Screen (84), panel (104), Help (52), Rec WAV (88).
        top=self.ex+self.ew-14
        c['rec_wav']=(top-92-112-60-44,self.ey+22)
        return c

class SlicerRecorder(FoldingCards,LegacyRecorder):
    version='main (0.4.2 development)'
    geometry_class=Geometry
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS

    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        state['samples']=[{'path':str(self.sample.resolve()),'name':self.sample.name}]
        state['activeSample']=0
        self.layout.write_text(json.dumps(state,indent=2))

    def prepare_app(self):
        self.card('settings',False);self.card('sessions',True)
        self.ctrl('import');self.choose(self.layout);sleep(3)
        self.card('sessions',False);self.focus_field();self.key('space');sleep(2)
        self.snapshot('00-playing')

    def perform(self):
        self.begin('02-title','Slicer — a sample-slicing instrument by ixi audio.');self.hold(6);self.end_scene()
        self.begin('03-loops',LOOPS);self.hold(7);self.end_scene()
        self.begin('04-box','Move a coloured box to change stereo pan and layer volume.');self.field(BOXES[0],(.67,.22));self.hold(3);self.field((.67,.22),(.67,.42));self.hold(3);self.end_scene()
        self.begin('05-white','The white control node changes where the slices start.');self.field(NODES[0],(.72,.16));self.hold(5);self.end_scene()
        self.begin('06-black','The black control node changes slice length.');self.field(NODES[1],(.25,.87));self.hold(5);self.end_scene()
        self.begin('07-grey','The grey node controls pitch and its spread across layers.');self.field(NODES[2],(.42,.34));self.hold(3);self.field((.42,.34),(.65,.62));self.hold(4);self.end_scene()
        self.begin('08-grid',GRID);self.card('settings',True)
        self.select_combo('grid',2,4);self.select_combo('scale',12,16);self.hold(9)
        self.card('settings',False);self.end_scene()
        self.begin('09-layers','Change the number of layers, then scramble their positions.');self.select_combo('layers',5,8);self.hold(3);self.focus_field();self.key('l');self.hold(8);self.end_scene()
        self.begin('10-auto','Automatic box movement makes the sound evolve on its own.');self.focus_field();self.key('a');self.hold(12);self.key('a');self.end_scene()
        self.begin('11-region','Limit playback to a region of the sound and reverse it.');self.drag(self.controls['region_end'],(round(self.geo.left+.76*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2);self.hold(3);self.ctrl('reverse_on');self.hold(5);self.end_scene()
        self.begin('12-resample',RESAMPLE);self.card('sampling',True)
        self.ctrl('make_active');resampled=NativeRecorder.record_resample(self,6)
        self.card('sampling',False);self.end_scene()
        self.begin('13-field',FIELD);self.focus_field();self.key('c');self.hold(17);self.end_scene()
        self.begin('14-formats',FORMATS);self.hold(7);self.end_scene()
        self.begin('15-download',DOWNLOAD);self.hold(6);self.end_scene()
        self.close_capture()
        self.post_capture_check(lambda:self.check_saved(NativeRecorder.save_native(self),resampled),lambda:self.key('c'))

    @staticmethod
    def check_saved(state,resampled):
        if state.get('layerCount')!=6:raise RuntimeError('Expected six layers. Inspect menu-layers-selected.png and saved-session.json.')
        if not state.get('reverse'):raise RuntimeError('Reverse did not take effect.')
        names=NativeRecorder.names(state)
        idx=state.get('activeSample',-1)
        if not 0<=idx<len(names) or names[idx]!=resampled.name:raise RuntimeError('Resampled sound is not active.')
        for i,origin in enumerate(NODES):
            node=state['nodes'][i]
            if abs(node['x']-origin[0])+abs(node['y']-origin[1])<.06:raise RuntimeError(f'Control node {i} did not move.')

def self_test(folder):
    test_old(folder)
    g=Geometry(259,115,1288,814)
    for card in ('settings','sessions','sampling'):
        g.open={k:k==card for k in g.open}
        assert g.layout(g.compact,g.open)[0]<=g.ah
        assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert g.compact
