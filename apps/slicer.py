"""Slicer v0.4.1 native storyboard. Coordinates derived from the tagged JUCE source.

Native capture is not yet locally validated. Assertions guard important scenes.
"""
import json, math, shutil, struct, wave
from pathlib import Path
from engine.recorder import Recorder
from engine.util import sleep, wait_for, output, SAMPLE_RATE
from engine.captions import INTRO, FORMATS, DOWNLOAD

TITLE='Slicer — Sample Slicing | ixi audio demo'
DESCRIPTION=('Slicer is a spatial sample-slicing instrument by ixi audio. Transform one sound into layered, evolving loops with control nodes, stereo movement and live resampling. Available as Standalone, VST3, LV2 (Linux) and AU (macOS).\n\nDownload: https://github.com/enrike/Slicer/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')
TRANSLATIONS={
    "ixi audio is an experimental music software and artistic research project.": [
        "ixi audio es un proyecto de software musical\nexperimental e investigación artística.",
        "ixi audio er verkefni á sviði tilraunakennds\ntónlistarhugbúnaðar og listrænna rannsókna.",
        "ixi audio musika-software esperimentala eta\nikerketa artistikoa uztartzen dituen proiektua da."
    ],
    "Available as standalone, VST3, LV2 and AU (macOS).": [
        "Disponible en versión autónoma (standalone),\nVST3, LV2 y AU (macOS).",
        "Fæst sem sjálfstætt forrit og sem\nVST3-, LV2- og AU-viðbætur (AU á macOS).",
        "Aplikazio autonomo (standalone) gisa eta\nVST3, LV2 eta AU (macOS) plugin gisa eskuragarri."
    ],
    "Download at www.ixi-audio.net.": [
        "Descárgalo en www.ixi-audio.net.",
        "Sæktu Slicer á www.ixi-audio.net.",
        "Deskargatu Slicer www.ixi-audio.net webgunean."
    ],
    "Record your performance directly to a stereo WAV file.": [
        "Graba tu interpretación directamente en un archivo WAV estéreo.",
        "Taktu flutninginn upp beint í steríó WAV-skrá.",
        "Grabatu zure emanaldia zuzenean WAV estereo fitxategi batean."
    ],
    "Slicer — a sample-slicing instrument by ixi audio.": [
        "Slicer — instrumento de fragmentación de muestras de ixi audio.",
        "Slicer — hljóðsýnisneiðari frá ixi audio.",
        "Slicer — ixi audioren soinu-laginak zatitzeko tresna."
    ],
    "Load a sound. Each layer plays a looping slice of the same sample.": [
        "Carga un sonido. Cada capa reproduce en bucle\nun fragmento de la misma muestra.",
        "Hladdu inn hljóði. Hvert lag spilar sneið\núr sama hljóðsýni í lykkju.",
        "Kargatu soinua. Geruza bakoitzak lagin beraren\nzati bat begiztan erreproduzitzen du."
    ],
    "Move a coloured box to change stereo pan and layer volume.": [
        "Mueve una caja de color para cambiar\nel panorama y el volumen de la capa.",
        "Færðu litaðan reit til að breyta víðómsstaðsetningu\nog hljóðstyrk lagsins.",
        "Mugitu koloretako kutxa geruzaren\nestereo-panorama eta bolumena aldatzeko."
    ],
    "The white control node changes where the slices start.": [
        "El nodo blanco cambia el punto\ndonde comienzan los fragmentos.",
        "Hvíti stýrihnúturinn breytir upphafsstað sneiðanna.",
        "Kontrol-nodo zuriak zatien hasierako puntua aldatzen du."
    ],
    "The black control node changes slice length.": [
        "El nodo negro cambia la longitud de los fragmentos.",
        "Svarti stýrihnúturinn breytir lengd sneiðanna.",
        "Kontrol-nodo beltzak zatien luzera aldatzen du."
    ],
    "The grey node controls pitch and its spread across layers.": [
        "El nodo gris controla la altura tonal\ny su distribución entre las capas.",
        "Grái hnúturinn stýrir tónhæð og dreifingu hennar milli laga.",
        "Nodo grisak tonu-altuera eta geruzen arteko\nbanaketa kontrolatzen ditu."
    ],
    "Mute individual layers with the number keys.": [
        "Silencia capas individuales con las teclas numéricas.",
        "Þaggaðu niður í einstökum lögum með tölutökkunum.",
        "Isilarazi geruza bakoitza zenbaki-teklekin."
    ],
    "Change the number of layers, then scramble their positions.": [
        "Cambia el número de capas y redistribuye\nsus posiciones al azar.",
        "Breyttu fjölda laga og dreifðu þeim síðan af handahófi.",
        "Aldatu geruza kopurua eta nahastu haien posizioak ausaz."
    ],
    "Automatic box movement makes the sound evolve on its own.": [
        "El movimiento automático de las cajas\nhace que el sonido evolucione por sí solo.",
        "Sjálfvirk hreyfing reitanna lætur hljóðið þróast af sjálfu sér.",
        "Kutxen mugimendu automatikoak soinua berez garatzea eragiten du."
    ],
    "Limit playback to a region of the sound and reverse it.": [
        "Limita la reproducción a una región del sonido e inviértela.",
        "Takmarkaðu spilun við svæði hljóðsins og spilaðu það aftur á bak.",
        "Mugatu erreprodukzioa soinuaren eremu batera eta alderantzikatu."
    ],
    "Resample Slicer's own output into a new sound in the library.": [
        "Remuestrea la salida de Slicer y crea\nun sonido nuevo en la biblioteca.",
        "Endursamplaðu úttak Slicer og búðu til nýtt hljóð í safninu.",
        "Berriz lagindu Slicerren irteera eta sortu soinu berri bat liburutegian."
    ],
    "Save the layout, settings and sample references as a session.": [
        "Guarda la disposición, los ajustes y las referencias\na las muestras en una sesión.",
        "Vistaðu uppsetningu, stillingar og tilvísanir\ní hljóðsýni sem vinnulotu.",
        "Gorde antolaketa, ezarpenak eta laginen\nerreferentziak saio batean."
    ]
}

BOXES=[(.18,.22),(.76,.38),(.29,.64),(.73,.81)]
NODES=[(.32,.14),(.59,.87),(.50,.50)]


def make_sound(path):
    """Original six-second source with varied percussive and pitched material."""
    tones=[110,165,220,146.83,196,261.63,130.81,233.08]
    duration=6
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,SAMPLE_RATE,0,'NONE','not compressed'))
        data=bytearray()
        for i in range(duration*SAMPLE_RATE):
            t=i/SAMPLE_RATE; k=min(7,int(t/.75));p=t-k*.75;f=tones[k]
            envelope=min(1,p/.008)*min(1,(.75-p)/.025)
            v=(.10*math.sin(2*math.pi*f*p)+.045*math.sin(2*math.pi*f*2.01*p))*math.exp(-p*3.1)
            v+=.065*math.sin(2*math.pi*(780+140*k)*p)*math.exp(-p*24)
            v+=.035*math.sin(2*math.pi*(f/2)*p)*math.sin(math.pi*p/.75)
            data+=struct.pack('<h', int(max(-1,min(1,v*envelope))*32767))
        w.writeframes(data)


def setup_samples(folder):
    folder.mkdir(parents=True,exist_ok=True)
    audio=folder/'Demo textures.wav';make_sound(audio)
    data={'app':'Slicer','version':2,'layerCount':4,
          'boxes':[{'x':x,'y':y,'m':False,'vx':vx,'vy':vy} for (x,y),(vx,vy) in zip(BOXES,[(.24,.15),(-.21,.16),(.12,-.20),(-.18,-.13)])],
          'nodes':[{'x':x,'y':y,'vx':0,'vy':0} for x,y in NODES],
          'lockNodeAxes':[{'x':False,'y':False} for _ in NODES],
          'clip':{'start':0,'end':1},'pitch':{'b':-12,'c':0,'t':12,'micro':False},
          'reverse':False,'invertPan':False,'bounce':True,'auto':{'box':0},
          'masterDb':-8,'master':10**(-8/20),'bgColor':'#e5e7eb','pitchGrid':'off','guides':True,
          'samples':[],'activeSample':-1}
    layout=folder/'Demo layout.json';layout.write_text(json.dumps(data,indent=2))
    return layout,audio


class Geometry:
    def __init__(self,x,y,w,h):
        self.x=x;self.y=y;self.w=w;self.h=h
        self.ex=x+4;self.ey=y+30;self.ew=w-8;self.eh=h-34
        self.pw=max(290,min(350,int(self.ew*.24)));self.aw=self.ew-self.pw;self.ah=self.eh-44
        self.ax=self.ex;self.ay=self.ey+44
        self.compact=self.layout_height(False)>self.ah
        # The panel uses a viewport trimmed one pixel at the left. If a
        # scrollbar is needed, its width is deducted from the content area.
        scroll=14 if self.layout_height(self.compact)>self.ah else 0
        self.left=self.ex+self.aw+1+14
        self.right=self.ex+self.ew-14-scroll

    @staticmethod
    def layout_height(compact):
        # InspectorPanel::layout() at v0.4.1, including RegionSection::kHeight.
        mt,sec,pad,gap=(3,6,6,5) if compact else (5,11,8,6)
        combo=btn=20 if compact else 22
        big=22 if compact else 24
        samples=2*pad+16+mt+combo+mt+20+sec+62+sec+22+gap
        layers=2*pad+22+sec+17+btn+mt+btn+sec+16+3*(18 if compact else 20)+sec+22+mt+22+gap
        sampling=2*pad+16+mt+combo+mt+20+mt+20+mt+big+gap
        settings=2*pad+16+mt+26+20+sec+(16 if compact else 17)+20+13+(4 if compact else 6)+22+sec+22+gap
        return 12+samples+layers+sampling+settings-gap

    def point(self,p):
        return round(self.ax+p[0]*self.aw),round(self.ay+p[1]*self.ah)

    def controls(self):
        c=self.compact;mt,sec,pad,gap=(3,6,6,5) if c else (5,11,8,6)
        combo=btn=20 if c else 22;big=22 if c else 24;L,R=self.left,self.right
        P=lambda x,y:(round(x),round(self.ay+y))
        y=6+pad+16+mt+combo+mt
        result={'load':P(L+62,y+10)}
        y+=20+sec
        result['region_end']=P(R-4,y+34)
        y+=62+sec
        result['reverse_on']=P(L+(R-L-10)/2-12,y+11)
        y+=22+pad+gap+pad
        result['layers']=P(R-26,y+11)
        y+=22+sec+17+btn+mt+btn+sec+16+3*(18 if c else 20)+sec+22+mt+22+pad+gap+pad
        y+=16+mt
        result['source']=P(R-25,y+combo/2)
        y+=combo+mt+20+mt+20+mt
        result['record']=P((L+R)/2,y+big/2)
        y+=big+pad+gap+pad+16+mt
        result['import']=P(R-25,y+11);result['save']=P(R-76,y+11)
        top=self.ex+self.ew-14
        result['rec_wav']=(top-164-44,self.ey+22)
        result['play']=(top-819,self.ey+22)
        return result


class SlicerRecorder(Recorder):
    app_name='Slicer'
    version='v0.4.1'
    geometry_class=Geometry
    min_height=760
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS

    def prepare_files(self):
        self.layout,self.sample=setup_samples(self.work/'samples')

    def prepare_app(self):
        self.ctrl('import');self.choose(self.layout);sleep(2);self.snapshot('00-loaded-layout')

    def field(self,from_pt,to_pt):
        self.drag(self.geo.point(from_pt),self.geo.point(to_pt))

    def focus_field(self):
        self.click(self.geo.point((.03,.03)))

    def save_proof(self):
        def find():
            for path in self.work.rglob('*.json'):
                if path==self.layout or not path.name.lower().startswith('demo-performance'):continue
                try:data=json.loads(path.read_text())
                except (OSError,ValueError):continue
                if data.get('app')=='Slicer' and isinstance(data.get('nodes'),list):return path
        path=wait_for(find,'native Slicer session export',10)
        state=json.loads(path.read_text());shutil.copy2(path,self.diagnostic/'saved-session.json')
        if state.get('layerCount')!=6:raise RuntimeError(f"Expected six layers in saved session; got {state.get('layerCount')}. See menu-layers-selected.png.")
        if not state.get('reverse'):raise RuntimeError('Reverse did not take effect.')
        if not any(Path(s.get('path','')).name.startswith('rec-') for s in state.get('samples',[])):raise RuntimeError('Resampling missing from saved sample library.')
        for i,origin in enumerate(NODES):
            node=state['nodes'][i]
            if abs(node['x']-origin[0])+abs(node['y']-origin[1])<.06:raise RuntimeError(f'Control node {i} did not move.')
        return state

    def perform(self):
        self.begin('02-title','Slicer — a sample-slicing instrument by ixi audio.');self.hold(5);self.end_scene()
        self.begin('03-load','Load a sound. Each layer plays a looping slice of the same sample.');self.ctrl('load');self.choose(self.sample);sleep(2);self.ctrl('play');self.hold(5);self.end_scene()
        self.begin('04-box','Move a coloured box to change stereo pan and layer volume.');self.field(BOXES[0],(.67,.22));self.hold(2);self.field((.67,.22),(.67,.42));self.hold(2);self.end_scene()
        self.begin('05-white','The white control node changes where the slices start.');self.field(NODES[0],(.72,.16));self.hold(3);self.end_scene()
        self.begin('06-black','The black control node changes slice length.');self.field(NODES[1],(.25,.87));self.hold(3);self.end_scene()
        self.begin('07-grey','The grey node controls pitch and its spread across layers.');self.field(NODES[2],(.42,.34));self.hold(3);self.field((.42,.34),(.65,.62));self.hold(3);self.end_scene()
        self.begin('08-mute','Mute individual layers with the number keys.');self.focus_field();self.key('2');self.hold(2);self.key('3');self.hold(2);self.key('2');self.key('3');self.hold(2);self.end_scene()
        self.begin('09-layers','Change the number of layers, then scramble their positions.');self.select_combo('layers',5,8);self.hold(3);self.focus_field();self.key('l');self.hold(3);self.end_scene()
        self.begin('10-auto','Automatic box movement makes the sound evolve on its own.');self.focus_field();self.key('a');self.hold(7);self.key('a');self.end_scene()
        self.begin('11-region','Limit playback to a region of the sound and reverse it.');self.drag(self.controls['region_end'],(round(self.geo.left+.76*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2);self.hold(3);self.ctrl('reverse_on');self.hold(4);self.end_scene()
        self.begin('12-resample',"Resample Slicer's own output into a new sound in the library.");self.select_combo('source',3,5);self.ctrl('record');self.hold(5);self.ctrl('record');self.hold(3);self.end_scene()
        resampled=sorted(self.home.rglob('rec-*.wav'))
        if not resampled:raise RuntimeError('No resampled WAV found: inspect Sampling screenshots.')
        self.verify_sample_audio(resampled[-1])
        self.begin('13-session','Save the layout, settings and sample references as a session.');self.ctrl('save');self.choose(self.home/'Documents'/'Demo-performance.json');self.hold(3);self.end_scene();self.save_proof()
        self.begin('14-wav','Record your performance directly to a stereo WAV file.');self.ctrl('rec_wav');self.hold(5);self.ctrl('rec_wav');self.choose(self.home/'Documents'/'Demo-performance.wav');self.hold(2);self.end_scene()
        path=wait_for(lambda:next(iter(self.work.rglob('Demo-performance*.wav')),None),'saved performance WAV',10)
        meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
        if not any(s.get('channels')==2 for s in meta['streams']):raise RuntimeError('Performance WAV is not stereo.')
        self.begin('15-formats',FORMATS);self.hold(5);self.end_scene()
        self.begin('16-download',DOWNLOAD);self.hold(4);self.end_scene();self.cues[-1][1]=self.elapsed()


def self_test(folder):
    layout,audio=setup_samples(folder)
    state=json.loads(layout.read_text())
    assert len(state['boxes'])==4 and len(state['nodes'])==3
    with wave.open(str(audio)) as w:assert w.getnchannels()==1 and w.getframerate()==SAMPLE_RATE and w.getnframes()==6*SAMPLE_RATE
    g=Geometry(259,115,1288,814)
    assert g.compact and all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in map(g.point,BOXES+NODES))

