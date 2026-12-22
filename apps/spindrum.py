"""SpinDrum v0.2.0: irregular, interlocking rotational rhythms.

Source-calibrated against the official JUCE v0.2.0 pre-release. Native capture
needs a local rehearsal. All audio examples are synthesized at runtime.
"""
import json, math, random, shutil, struct, wave
from pathlib import Path
from engine.recorder import Recorder
from engine.util import sleep, wait_for, SAMPLE_RATE
from engine.captions import INTRO, FORMATS, DOWNLOAD

TITLE='SpinDrum — Rotating Polyrhythms | ixi audio demo'
DESCRIPTION=('SpinDrum by ixi audio is an experimental rhythm instrument: each rotating square triggers a sound, and independently timed spins create polyrhythms, phasing, shifting textures and unexpected patterns. Move the spins in stereo space, manipulate pitch, pause individual rotations and resample the result. Available as standalone, VST3, LV2 and AU (macOS).\n\nDownload: https://github.com/enrike/SpinDrum/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')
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
        "Sæktu SpinDrum á www.ixi-audio.net.",
        "Deskargatu SpinDrum www.ixi-audio.net webgunean."
    ],
    "Record your performance directly to a stereo WAV file.": [
        "Graba tu interpretación directamente en un archivo WAV estéreo.",
        "Taktu flutninginn upp beint í steríó WAV-skrá.",
        "Grabatu zure emanaldia zuzenean WAV estereo fitxategi batean."
    ],
    "SpinDrum — a polyrhythmic instrument by ixi audio.": [
        "SpinDrum — instrumento polirrítmico de ixi audio.",
        "SpinDrum — fjölrytma hljóðfæri frá ixi audio.",
        "SpinDrum — ixi audioren erritmo anitzeko tresna."
    ],
    "Load a sound, then hold 3 and click to create a three-hit spin.": [
        "Carga un sonido, mantén pulsado el 3 y haz clic\npara crear un giro de tres golpes.",
        "Hladdu inn hljóði, haltu 3 inni og smelltu\ntil að búa til snúningshring með þremur slögum.",
        "Kargatu soinua, mantendu 3 sakatuta eta egin klik\nhiru kolpeko biraketa sortzeko."
    ],
    "Each square triggers the sound as it passes the top of the ring.": [
        "Cada cuadrado dispara el sonido al pasar\npor la parte superior del círculo.",
        "Hver ferningur kveikir á hljóðinu þegar hann fer\nyfir efsta punkt hringsins.",
        "Karratu bakoitzak soinua abiarazten du\nzirkuluaren goiko puntutik igarotzean."
    ],
    "Add five hits in three beats against the first three in four.": [
        "Añade cinco golpes en tres pulsos frente\na los tres golpes en cuatro pulsos del primer giro.",
        "Bættu fimm slögum á þremur sláttum við\nfyrri þrjú slögin á fjórum sláttum.",
        "Gehitu bost kolpe hiru pultsutan,\nlehenengoaren hiru kolpeak lau pultsutan diren bitartean."
    ],
    "A seven-hit spin over five beats creates another moving pattern.": [
        "Un giro de siete golpes en cinco pulsos\ncrea otro patrón cambiante.",
        "Hringur með sjö slögum á fimm sláttum\nbýr til annað síbreytilegt mynstur.",
        "Bost pultsuko zazpi kolpeko biraketak\nbeste patroi aldakor bat sortzen du."
    ],
    "Move the spins: horizontal position is pan, vertical position is pitch.": [
        "Mueve los giros: la posición horizontal controla\nel panorama y la vertical la altura tonal.",
        "Færðu hringina: lárétt staða stýrir staðsetningu í steríói,\nlóðrétt staða stýrir tónhæð.",
        "Mugitu biraketak: posizio horizontalak estereo-panorama\nkontrolatzen du eta bertikalak tonu-altuera."
    ],
    "Change one turn length while the others keep spinning.": [
        "Cambia la duración de un giro\nmientras los demás siguen girando.",
        "Breyttu lengd eins snúnings á meðan hinir halda áfram.",
        "Aldatu biraketa baten iraupena besteek biratzen jarraitzen duten bitartean."
    ],
    "Hold a spin briefly and release it to create independent phase shifts.": [
        "Detén un giro un instante y suéltalo\npara crear desfases independientes.",
        "Stöðvaðu einn hring stutta stund og slepptu honum\ntil að mynda sjálfstæðar fasatilfærslur.",
        "Eutsi biraketa bati une batez eta askatu\nfase-desplazamendu independenteak sortzeko."
    ],
    "Mute one spin, then bring it back into the changing rhythm.": [
        "Silencia un giro y reincorpóralo al ritmo cambiante.",
        "Þaggaðu niður í einum hring og færðu hann svo\ninn í síbreytilegan taktinn aftur.",
        "Isilarazi biraketa bat eta txertatu berriro erritmo aldakorrean."
    ],
    "Shorten the sample region and reverse it for a different texture.": [
        "Acorta la región de la muestra e inviértela\npara obtener otra textura.",
        "Styttu spilunarsvæði hljóðsýnisins og spilaðu það\naftur á bak til að fá aðra áferð.",
        "Laburtu laginaren erreprodukzio-eremua eta\nalderantzikatu testura desberdin bat lortzeko."
    ],
    "Let the different cycles drift against each other.": [
        "Deja que los diferentes ciclos se desfasen entre sí.",
        "Leyfðu ólíkum hringrásum að færast úr fasa hver við aðra.",
        "Utzi ziklo desberdinei elkarren artean desfasatzen."
    ],
    "Resample the tangled rhythm into a new sound.": [
        "Remuestrea el ritmo entrelazado en un nuevo sonido.",
        "Endursamplaðu samtvinnaðan taktinn í nýtt hljóð.",
        "Berriz lagindu erritmo korapilatsua soinu berri batean."
    ],
    "Use the resampled rhythm in a fourth spin with a seven-beat turn.": [
        "Usa el ritmo remuestreado en un cuarto giro\nde siete pulsos.",
        "Notaðu endursamplaða taktinn í fjórða hringinn\nmeð sjö slátta snúningi.",
        "Erabili berriz lagindutako erritmoa zazpi pultsuko\nlaugarren biraketa batean."
    ],
    "Save the spins, samples, settings and their phases as a session.": [
        "Guarda los giros, las muestras, los ajustes\ny sus fases en una sesión.",
        "Vistaðu hringina, hljóðsýnin, stillingarnar\nog fasa þeirra sem vinnulotu.",
        "Gorde biraketak, laginak, ezarpenak eta haien faseak saio batean."
    ]
}

# Positions in native SpinDrum normalized field coordinates (y increases upwards).
A=(.22,.41)
B=(.71,.56)
C=(.38,.79)
A_MOVED=(.53,.25)
B_MOVED=(.82,.38)
D=(.15,.20)
# Native turn menu indices are defined by TURN_CHOICES in Model.h.
TURN_CHOICES=(.25,.5,1,1.5,2,3,4,5,6,7,8,12,16,24,32,48,64)


def write_hit(path,kind):
    """Three distinct original percussion textures (no recordings or samples committed)."""
    rng=random.Random(3107 if kind=='metal' else 117)
    duration={'bass':.64,'metal':.52,'crackle':.91}[kind]
    noise_low=0.
    with wave.open(str(path),'wb') as w:
        w.setparams((1,2,SAMPLE_RATE,0,'NONE','not compressed'))
        data=bytearray()
        for i in range(round(SAMPLE_RATE*duration)):
            t=i/SAMPLE_RATE
            n=rng.uniform(-1,1)
            noise_low+=.09*(n-noise_low)
            if kind=='bass':
                phase=2*math.pi*(48*t+5.0*(1-math.exp(-35*t)))
                v=.24*math.sin(phase)*math.exp(-8*t)+.035*n*math.exp(-200*t)
            elif kind=='metal':
                v=sum(a*math.sin(2*math.pi*f*t)*math.exp(-decay*t)
                      for f,a,decay in [(335,.06,18),(617,.055,22),(1109,.041,30),(1967,.026,40),(2913,.020,65)])
                v+=.035*(n-noise_low)*math.exp(-60*t)
            else:
                # Small irregular clusters inside each hit, rather than a uniform tick.
                v=0.
                for j,onset in enumerate((0,.047,.119,.237,.391,.61)):
                    dt=t-onset
                    if 0<=dt<.17:
                        env=min(1,dt/.004)*math.exp(-22*dt)
                        v+=env*(.050*(n-noise_low)+.032*math.sin(2*math.pi*(470+233*j)*dt))
            v*=min(1,t/.004,(duration-t)/.025)
            data+=struct.pack('<h', int(max(-1,min(1,v))*32767))
        w.writeframes(data)


def setup_samples(folder):
    folder.mkdir(parents=True,exist_ok=True)
    sounds={}
    for name,kind in [('Low pulse','bass'),('Uneven metal','metal'),('Crackle clusters','crackle')]:
        path=folder/(name+'.wav');write_hit(path,kind);sounds[kind]=path
    # Fresh session: no spins or samples. The video actually demonstrates loading and creation.
    data={'app':'SpinDrum','version':1,
          'settings':{'masterVolumeDb':-6,'tempo':112,'sync':False,'pitchMin':-12,'pitchMax':12,
                      'pitchGrid':'off','pitchOn':True,'panOn':True,'background':'#ffffff','guides':True},
          'samples':[],'activeSample':0,'spins':[],'selected':[],
          'current':{'squares':3,'sample':-1,'regionStart':0,'regionEnd':1,'volumeDb':-5,
                     'turnBeats':4,'mute':False,'reverse':False}}
    layout=folder/'Demo layout.json';layout.write_text(json.dumps(data,indent=2))
    return layout,sounds


class Geometry:
    def __init__(self,x,y,w,h):
        self.x=x;self.y=y;self.w=w;self.h=h
        # The same standalone JUCE title bar/border as Lauki.
        self.ex=x+4;self.ey=y+30;self.ew=w-8;self.eh=h-34
        self.pw=max(300,min(350,int(self.ew*.25)))
        self.aw=self.ew-self.pw-1;self.ah=self.eh-44
        self.ax=self.ex;self.ay=self.ey+44
        # InspectorContent::resized at v0.2.0; body fits the default 960 px editor.
        scroll=8 if self.ah<self.layout_height() else 0
        self.left=self.ex+self.ew-self.pw+18
        self.right=self.ex+self.ew-18-scroll

    @staticmethod
    def layout_height():
        # SPIN + GENERAL + SAMPLING + SETTINGS & SESSIONS including gaps.
        return 728+46+11+16+21+12+4+22+11+24+8+6

    def point(self,p):
        return round(self.ax+p[0]*self.aw),round(self.ay+(1-p[1])*self.ah)

    def controls(self):
        L,R=self.left,self.right
        P=lambda x,y:(round(x),round(self.ay+y))
        # Vertical coordinates come from exact card layout in InspectorComponent.cpp.
        return {'turn':P(R-97,108),'load':P(L+58,282),
                'reverse_on':P(R-18,308),'region_end':P(R-3,365),
                'source':P(R-24,617),'record':P((L+R)/2,673),
                'import':P(R-25,739),'save':P(R-76,739),
                'rec_wav':(self.ex+self.ew-14-112-60-64,self.ey+22)}


class SpinDrumRecorder(Recorder):
    app_name='SpinDrum'
    version='v0.2.0'
    geometry_class=Geometry
    min_height=925
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS

    def prepare_files(self):
        self.layout,self.sounds=setup_samples(self.work/'samples')

    def prepare_app(self):
        self.ctrl('import');self.choose(self.layout);sleep(1.7);self.snapshot('00-loaded-layout')

    def deselect(self):
        # Empty field point, away from all demo spins.
        self.click(self.geo.point((.94,.09)))

    def select(self,p):
        self.click(self.geo.point(p))

    def load_sound(self,kind):
        self.deselect();self.ctrl('load');self.choose(self.sounds[kind]);sleep(1.5)

    def create(self,n,p):
        # Holding a real digit while clicking is the native SpinDrum gesture.
        self.deselect();self.x('keydown',str(n%10));sleep(.30)
        try:self.click(self.geo.point(p))
        finally:self.x('keyup',str(n%10))
        sleep(.45)

    def turn(self,beats):
        self.select_combo('turn',TURN_CHOICES.index(beats),len(TURN_CHOICES))

    def hold_spin(self,p,seconds):
        self.select(p);self.x('keydown','e')
        try:self.hold(seconds)
        finally:self.x('keyup','e')
        sleep(.25)

    def save_proof(self):
        def find():
            for path in self.work.rglob('*.json'):
                if path==self.layout:continue
                try:data=json.loads(path.read_text())
                except (OSError,ValueError):continue
                if isinstance(data,dict) and data.get('app')=='SpinDrum' and data.get('savedAt') and isinstance(data.get('spins'),list):return path
        path=wait_for(find,'native SpinDrum session export',10)
        state=json.loads(path.read_text());shutil.copy2(path,self.diagnostic/'saved-session.json')
        spins={s.get('squares'):s for s in state.get('spins',[])}
        if len(state.get('spins',[]))!=4 or set(spins)!={3,4,5,7}:raise RuntimeError('Expected four distinct spins: 3, 5, 7 and 4 hits.')
        for shape,beats in [(3,4),(5,6),(7,5),(4,7)]:
            if abs(spins[shape].get('turnBeats',0)-beats)>.01:raise RuntimeError(f'Spin {shape}: expected {beats} beats per turn.')
        if not spins[7].get('reverse') or spins[7].get('regionEnd',1)>.96:raise RuntimeError('Reverse or region edit did not take effect.')
        samples=state.get('samples',[])
        names=[Path(x.get('path','')).name for x in samples]
        for name in ('Low pulse.wav','Uneven metal.wav','Crackle clusters.wav'):
            if name not in names:raise RuntimeError(f'Missing source sample {name}.')
        index=spins[4].get('sample',-1)
        if not 0<=index<len(names) or not names[index].startswith('rec-'):raise RuntimeError('Fourth spin did not receive the resampled rhythm.')
        if abs(spins[3]['x']-A_MOVED[0])+abs(spins[3]['y']-A_MOVED[1])>.10:raise RuntimeError('First spin did not move to expected location.')
        print('Validated four native spins, different turn lengths, edited region and resampled sound.',flush=True)

    def perform(self):
        self.begin('02-title','SpinDrum — a polyrhythmic instrument by ixi audio.');self.hold(4);self.end_scene()
        self.begin('03-load','Load a sound, then hold 3 and click to create a three-hit spin.');self.load_sound('bass');self.create(3,A);self.turn(4);self.hold(3);self.end_scene()
        self.begin('04-ring','Each square triggers the sound as it passes the top of the ring.');self.hold(5);self.end_scene()
        self.begin('05-five','Add five hits in three beats against the first three in four.');self.load_sound('metal');self.create(5,B);self.turn(3);self.hold(5);self.end_scene()
        self.begin('06-seven','A seven-hit spin over five beats creates another moving pattern.');self.load_sound('crackle');self.create(7,C);self.turn(5);self.hold(6);self.end_scene()
        self.begin('07-space','Move the spins: horizontal position is pan, vertical position is pitch.');self.select(A);self.drag(self.geo.point(A),self.geo.point(A_MOVED));self.hold(2);self.select(B);self.drag(self.geo.point(B),self.geo.point(B_MOVED));self.hold(2);self.end_scene()
        self.begin('08-turn','Change one turn length while the others keep spinning.');self.select(B_MOVED);self.turn(6);self.hold(6);self.end_scene()
        self.begin('09-phase','Hold a spin briefly and release it to create independent phase shifts.');self.hold_spin(C,.91);self.hold(2.5);self.hold_spin(A_MOVED,1.37);self.hold(4);self.end_scene()
        self.begin('10-mute','Mute one spin, then bring it back into the changing rhythm.');self.select(B_MOVED);self.key('z');self.hold(3);self.key('z');self.hold(3);self.end_scene()
        self.begin('11-region','Shorten the sample region and reverse it for a different texture.');self.select(C);self.drag(self.controls['region_end'],(round(self.geo.left+.74*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2);self.ctrl('reverse_on');self.hold(5);self.end_scene()
        self.begin('12-drift','Let the different cycles drift against each other.');self.deselect();self.hold(8);self.end_scene()
        self.begin('13-resample','Resample the tangled rhythm into a new sound.');self.deselect();self.select_combo('source',3,5);self.ctrl('record');self.hold(5.5);self.ctrl('record');self.hold(3);self.end_scene()
        resampled=sorted(self.home.rglob('rec-*.wav'))
        if not resampled:raise RuntimeError('No resampled WAV found: check Sampling screenshots.')
        self.verify_sample_audio(resampled[-1])
        self.begin('14-four','Use the resampled rhythm in a fourth spin with a seven-beat turn.');self.create(4,D);self.turn(7)
        # Quiet the longer resampled sound so overlapping repeats do not swamp the mix.
        self.select(D)
        for _ in range(7):self.key('w')
        self.hold(8);self.end_scene()
        self.begin('15-session','Save the spins, samples, settings and their phases as a session.');self.ctrl('save');self.choose(self.home/'Documents'/'Demo-performance.json');self.hold(3);self.end_scene();self.save_proof()
        self.begin('16-wav','Record your performance directly to a stereo WAV file.');self.ctrl('rec_wav');self.hold(6);self.ctrl('rec_wav');self.hold(1.5);self.end_scene()
        if not list(self.home.rglob('spindrum_*.wav')):raise RuntimeError('No recorded performance WAV found: check Rec WAV screenshot.')
        self.begin('17-formats',FORMATS);self.deselect();self.hold(5);self.end_scene()
        self.begin('18-download',DOWNLOAD);self.hold(4);self.end_scene();self.cues[-1][1]=self.elapsed()


def self_test(folder):
    layout,sounds=setup_samples(folder)
    state=json.loads(layout.read_text())
    assert state['app']=='SpinDrum' and state['spins']==[] and state['settings']['tempo']==112
    for path in sounds.values():
        with wave.open(str(path)) as w:assert w.getnchannels()==1 and w.getframerate()==SAMPLE_RATE and w.getnframes()>0
    g=Geometry(259,26,1288,994)
    assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in map(g.point,[A,B,C,A_MOVED,B_MOVED,D]))
    assert len(set((3/4,5/3,7/5,5/6,4/7)))==5

