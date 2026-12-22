"""Lauki v0.3.2 storyboard and native control coordinates."""
import json, shutil, tempfile, wave
from pathlib import Path
from engine.recorder import Recorder
from engine.util import sleep, wait_for, write_sample, SAMPLE_RATE
from engine.captions import INTRO, FORMATS, DOWNLOAD, LANGUAGES, write_captions, read_srt, write_fixed_english

TITLE = 'Lauki — Spatial Sampler | ixi audio demo'
DESCRIPTION = ('Lauki is a spatial sampler by ixi audio. Explore sound, pitch and stereo space through a field of playable pads, with live looping, sample editing and resampling. Available as a standalone instrument and as VST3, LV2 and AU plug-ins (formats vary by platform).\n\nDownload: https://github.com/enrike/Lauki/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')
INTRO = 'ixi audio is an experimental music software and artistic research project.'
FORMATS = 'Available as standalone, VST3, LV2 and AU (macOS).'
DOWNLOAD = 'Download at www.ixi-audio.net.'
TRANSLATIONS = {
    "ixi audio is an experimental music software and artistic research project.": [
        "ixi audio es un proyecto de software musical\nexperimental e investigación artística.",
        "ixi audio er verkefni á sviði tilraunakennds\ntónlistarhugbúnaðar og listrænna rannsókna.",
        "ixi audio musika-software esperimentala eta\nikerketa artistikoa uztartzen dituen proiektua da."
    ],
    "Lauki — a spatial sampler by ixi audio.": [
        "Lauki — un sampler espacial de ixi audio.",
        "Lauki — hljóðsamplari með rýmisstýringu frá ixi audio.",
        "Lauki — ixi audioren sampler espaziala."
    ],
    "Load your own sounds and assign them to pads.": [
        "Carga tus propios sonidos y asígnalos a los pads.",
        "Hladdu inn eigin hljóðum og úthlutaðu þeim á hljóðreiti.",
        "Kargatu zure soinuak eta esleitu pad-ei."
    ],
    "Click a pad to start or stop its loop.": [
        "Haz clic en un pad para iniciar o detener su bucle.",
        "Smelltu á hljóðreit til að hefja eða stöðva lykkju.",
        "Egin klik pad batean haren begizta abiarazteko edo gelditzeko."
    ],
    "Horizontal position controls stereo pan.\nVertical position controls pitch.": [
        "La posición horizontal controla el panorama estéreo.\nLa vertical controla la altura tonal.",
        "Lárétt staða stýrir staðsetningu í steríói.\nLóðrétt staða stýrir tónhæð.",
        "Posizio horizontalak estereo-panorama kontrolatzen du.\nPosizio bertikalak tonu-altuera kontrolatzen du."
    ],
    "Play several pads together to build layered patterns.": [
        "Toca varios pads a la vez para crear\npatrones de sonido superpuestos.",
        "Spilaðu á nokkra hljóðreiti í einu\ntil að byggja upp marglaga hljóðmynstur.",
        "Jo hainbat pad aldi berean\nsoinu-patroi gainjarriak sortzeko."
    ],
    "Change the sample region and reverse playback in real time.": [
        "Cambia la región de la muestra e invierte\nsu reproducción en tiempo real.",
        "Breyttu spilunarsvæði hljóðsýnisins og spilaðu það\naftur á bak í rauntíma.",
        "Aldatu laginaren erreprodukzio-eremua eta\nalderantzikatu erreprodukzioa denbora errealean."
    ],
    "Switch from looping to one-shot playback.": [
        "Pasa de reproducir en bucle a una sola reproducción.",
        "Skiptu úr lykkjuspilun yfir í staka spilun.",
        "Aldatu begiztako erreprodukziotik erreprodukzio bakarrera."
    ],
    "Use the pitch grid to play within a musical scale.": [
        "Usa la cuadrícula de afinación para tocar\ndentro de una escala musical.",
        "Notaðu tónhæðarnetið til að spila innan tónstiga.",
        "Erabili tonu-sareta musika-eskala baten barruan jotzeko."
    ],
    "Resample Lauki’s own output to create a new sound.": [
        "Remuestrea la salida de Lauki para crear un nuevo sonido.",
        "Endursamplaðu úttak Lauki til að búa til nýtt hljóð.",
        "Berriz lagindu Laukiren irteerako soinua soinu berri bat sortzeko."
    ],
    "Save your layout and sample settings as a session.": [
        "Guarda tu disposición y los ajustes de las muestras\ncomo una sesión.",
        "Vistaðu uppsetningu þína og stillingar hljóðsýna\nsem vinnulotu.",
        "Gorde zure antolaketa eta laginen ezarpenak saio gisa."
    ],
    "Record your performance directly to a stereo WAV file.": [
        "Graba tu interpretación directamente en un archivo WAV estéreo.",
        "Taktu flutninginn upp beint í steríó WAV-skrá.",
        "Grabatu zure emanaldia zuzenean WAV estereo fitxategi batean."
    ],
    "Available as standalone, VST3, LV2 and AU (macOS).": [
        "Disponible en versión autónoma (standalone),\nVST3, LV2 y AU (macOS).",
        "Fæst sem sjálfstætt forrit og sem\nVST3-, LV2- og AU-viðbætur (AU á macOS).",
        "Aplikazio autonomo (standalone) gisa eta\nVST3, LV2 eta AU (macOS) plugin gisa eskuragarri."
    ],
    "Download at www.ixi-audio.net.": [
        "Descárgalo en www.ixi-audio.net.",
        "Sæktu Lauki á www.ixi-audio.net.",
        "Deskargatu Lauki www.ixi-audio.net webgunean."
    ]
}
PTS = {'A': (-.65, 0), 'B': (-.28, .25), 'C': (.24, -.10), 'D': (.65, .42), 'E': (-.5, -.43), 'F': (.60, -.54), 'G': (-.06, -.66), 'H': (.08, .68), 'I': (-.67,.65), 'J': (.82,.05), 'K': (-.13,-.25), 'L': (.34,-.67)}
def setup_samples(folder):
    folder.mkdir(parents=True,exist_ok=True)
    glass=write_sample(folder/'Glass.wav','Glass',2.)
    mist=write_sample(folder/'Mist.wav','Mist',4.)
    wood=write_sample(folder/'Wood.wav','Wood',2.)
    pads=[]
    for i,(name,(x,y)) in enumerate(PTS.items()):
        sample=glass if name in 'CEH' else mist if name in 'DIJ' else None
        pads.append(dict(name=sample['name'] if sample else f'Pad {i+1}',sample=sample,normX=x,normY=y,volumeDb=-4.5,loop=True,retrigger=False,reverse=False,locked=False,trimStart=0,trimEnd=1))
    session=dict(app='Lauki',version=2)
    session.update({'global':{'pitchMin':-12,'pitchMax':12,'masterVolumeDb':-2,'backgroundColor':'#ffffff','pitchGrid':'off','loopXfade':True,'padAnimation':True},'pads':pads,'samples':[glass,mist],'selectedPadIndex':0})
    p=folder/'Demo layout.json';p.write_text(json.dumps(session,indent=2))
    return p,Path(wood['path'])


class Geometry:
    def __init__(self,x,y,w,h):
        # Standalone JUCE DocumentWindow has a 4px border, a 30px title bar;
        # screenshot and v0.3.2 source checked. Fixed layout, no UI emulation.
        self.x=x;self.y=y;self.w=w;self.h=h
        self.ex=x+4;self.ey=y+30;self.ew=w-8;self.eh=h-34
        self.pw=max(290,min(350,int(self.ew*.24)));self.aw=self.ew-self.pw-1;self.ah=self.eh-44
        self.ax=self.ex;self.ay=self.ey+44;self.left=self.ex+self.ew-self.pw+18;self.right=self.ex+self.ew-18
    def pad(self,p):
        x,y=p;return (round(self.ax+self.aw/2+x*(self.aw/2-14)),round(self.ay+self.ah/2-y*(self.ah/2-14)))
    def panel(self,x,y): return (round(x),round(self.ay+y))
    def controls(self):
        L,R=self.left,self.right;P=self.panel
        return {'load':P(L+62,76),'sample':P(R-20,47),'region_start':P(L+2,133),'region_end':P(R-2,133),'reverse_on':P(R-19,261),'loop_off':P(R-57,285),'move':P(L+60,400),'stop':P(R-65,400),'source':P(R-50,494),'threshold_off':P(L+58,521),'into_off':P(R-57,552),'record':P((L+R)/2,579),'import':P(R-25,645),'save':P(R-76,645),'grid':P(L+80,754),'rec_wav':(self.ex+self.ew-242,self.ey+22)}


class LaukiRecorder(Recorder):
    app_name='Lauki'
    version='v0.3.2'
    geometry_class=Geometry
    min_height=925
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS
    def prepare_files(self):
        self.pos=dict(PTS)
        self.layout,self.wood=setup_samples(self.work/'samples')
    def prepare_app(self):
        self.ctrl('import');self.choose(self.layout);sleep(2.0);self.snapshot('00-loaded-layout')
    def pad(self,name):return self.geo.pad(self.pos[name])
    def click_pad(self,name):self.click(self.pad(name))
    def move_pad(self,name,to):self.drag(self.pad(name),self.geo.pad(to));self.pos[name]=to
    def perform(self):
        self.begin('02-title','Lauki — a spatial sampler by ixi audio.');self.hold(5);self.end_scene()
        self.begin('03-import','Load your own sounds and assign them to pads.');self.ctrl('load');self.choose(self.wood);self.hold(4);self.end_scene()
        self.begin('04-loops','Click a pad to start or stop its loop.');self.click_pad('A');self.hold(1.4);self.click_pad('A');self.hold(2.4);self.click_pad('B');self.hold(3);self.click_pad('B');self.hold(1.5);self.end_scene()
        self.begin('05-spatial','Horizontal position controls stereo pan.\nVertical position controls pitch.');self.ctrl('move');self.move_pad('A',(.53,0));self.hold(1.5);self.move_pad('A',(.53,.58));self.hold(1.5);self.move_pad('A',(-.34,.04));self.hold(2);self.ctrl('move');self.end_scene()
        self.begin('06-layer','Play several pads together to build layered patterns.');self.click_pad('C');self.hold(3);self.click_pad('D');self.hold(5);self.end_scene()
        self.begin('07-region','Change the sample region and reverse playback in real time.');self.ctrl('move');self.click_pad('A');self.ctrl('move');self.drag(self.controls['region_end'],(round(self.right()-0.47*(self.right()-self.geo.left)),self.controls['region_end'][1]),2);self.hold(3);self.ctrl('reverse_on');self.hold(4);self.end_scene()
        self.begin('08-one-shot','Switch from looping to one-shot playback.');self.ctrl('loop_off');self.click_pad('A');self.hold(2);self.click_pad('A');self.hold(1.4);self.click_pad('A');self.hold(2);self.end_scene()
        self.begin('09-scale','Use the pitch grid to play within a musical scale.');self.menu('grid',2);self.ctrl('move');self.move_pad('C',(.1,.45));self.hold(2);self.move_pad('C',(.1,-.28));self.hold(2);self.ctrl('move');self.end_scene()
        self.begin('10-resample','Resample Lauki’s own output to create a new sound.');self.menu('source',3);self.ctrl('threshold_off');self.ctrl('into_off');self.ctrl('record');self.hold(5.5);self.ctrl('record');self.hold(1.8);self.key('Escape');self.click_pad('F');self.hold(5);self.end_scene()
        if not list(self.home.rglob('rec-*.wav')):raise RuntimeError('No new resampled WAV found: check sampling screenshots.')
        self.begin('11-session','Save your layout and sample settings as a session.');self.ctrl('save');self.choose(self.home/'Documents'/'Demo-performance.json');self.hold(3);self.end_scene()
        # GTK save dialogs may resolve an absolute name relative to the selected
        # directory instead. Find the actual new native save, not the input layout.
        def native_session():
            for candidate in sorted(self.work.rglob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True):
                try:data=json.loads(candidate.read_text())
                except (OSError,ValueError):continue
                if isinstance(data,dict) and data.get('app')=='Lauki' and data.get('savedAt') and isinstance(data.get('pads'),list):
                    return candidate
            return None
        try:session_file=wait_for(native_session,'native saved session file',10)
        except RuntimeError:
            print('JSON files in disposable workspace:',[str(p.relative_to(self.work)) for p in self.work.rglob('*.json')],flush=True)
            raise
        print('Validated native save:',session_file.relative_to(self.work),flush=True)
        saved=json.loads(session_file.read_text());shutil.copy2(session_file,self.diagnostic/'saved-session.json')
        if len(saved.get('pads',[]))!=len(PTS):raise RuntimeError('The demo layout did not load correctly.')
        if not any((p.get('sample') or {}).get('name','').startswith('rec-') for p in saved['pads']):raise RuntimeError('The recorded sample was not assigned to a pad.')
        if not any(p.get('reverse') for p in saved['pads']):raise RuntimeError('Reverse control did not take effect.')
        if not any(p.get('loop') is False for p in saved['pads']):raise RuntimeError('One-shot control did not take effect.')
        if saved.get('global',{}).get('pitchGrid')!='scale':raise RuntimeError('Scale grid was not applied.')
        self.begin('12-wav','Record your performance directly to a stereo WAV file.');self.ctrl('rec_wav');self.hold(5);self.ctrl('rec_wav');self.hold(1.5);self.end_scene()
        if not list(self.home.rglob('lauki_*.wav')):raise RuntimeError('No performance WAV found: check Rec WAV screenshot.')
        self.begin('13-formats',FORMATS);self.key('Escape');self.hold(5);self.end_scene()
        self.begin('14-download',DOWNLOAD);self.hold(4);self.end_scene();self.cues[-1][1]=self.elapsed()
    def right(self):return self.geo.right

def self_test(folder):
    layout,wood=setup_samples(folder)
    data=json.loads(layout.read_text());assert len(data['pads'])==len(PTS)
    for wav in folder.glob('*.wav'):
        with wave.open(str(wav)) as w:assert w.getnchannels()==1 and w.getframerate()==SAMPLE_RATE and w.getnframes()>0
    g=Geometry(259,31,1288,984)
    assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in map(g.pad,PTS.values()))
