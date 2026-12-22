"""StockSynth v0.2.1: native spatial performance; verify locally before publication."""
import json, math
from engine.captions import INTRO, FORMATS, DOWNLOAD
from engine.util import sleep
from ._native import PanelGeometry, NativeRecorder, make_library, sample_refs, check_samples

C02="StockSynth turns a field of sound boxes into an instrument."
C03="Move the virtual microphone to listen to the boxes inside its circle."
C04="The closer a box is to the centre, the louder it sounds."
C05="Horizontal position controls stereo pan; vertical position controls pitch."
C06="Change the microphone's range to hear more or fewer sounds."
C07="Stutter mode retriggers each sample fifteen times per second."
C08="Gap loop repeats each complete sample with a short gap."
C09="Loop mode plays continuously. Right-click a box to mute or restore it."
C10="A pitch grid can constrain the boxes to musical pitches."
C11="Auto move lets the microphone wander and the field play itself."
C12="Resample the instrument's own output and assign it to a box."
C13="Save the field as a session and record your performance to stereo WAV."
TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["StockSynth convierte un campo de cajas sonoras en un instrumento.","StockSynth breytir svæði hljóðreita í hljóðfæri.","StockSynthek soinu-kutxen eremua musika-tresna bihurtzen du."],
    C03:["Mueve el micrófono virtual para escuchar las cajas dentro del círculo.","Færðu sýndarhljóðnemann til að hlusta á reitina innan hringsins.","Mugitu mikrofono birtuala zirkuluaren barruko kutxak entzuteko."],
    C04:["Cuanto más cerca del centro está una caja, más fuerte suena.","Því nær miðjunni sem reitur er, því hærra hljómar hann.","Kutxa erdigunetik zenbat eta hurbilago egon, orduan eta ozenago entzuten da."],
    C05:["La posición horizontal controla el panorama estéreo; la vertical, la altura tonal.","Lárétt staðsetning stýrir víðómsstaðsetningu; lóðrétt staðsetning stýrir tónhæð.","Posizio horizontalak estereo-panorama kontrolatzen du; bertikalak tonu-altuera."],
    C06:["Cambia el alcance del micrófono para escuchar más o menos sonidos.","Breyttu drægi hljóðnemans til að heyra fleiri eða færri hljóð.","Aldatu mikrofonoaren irismena soinu gehiago edo gutxiago entzuteko."],
    C07:["Stutter vuelve a disparar cada muestra quince veces por segundo.","Stutter-stillingin endurræsir hvert hljóðsýni fimmtán sinnum á sekúndu.","Stutter moduak lagin bakoitza segundoko hamabost aldiz berrabiarazten du."],
    C08:["Gap loop repite cada muestra completa con una breve pausa.","Gap loop endurtekur hvert hljóðsýni í heild með stuttu hléi.","Gap loop moduak lagin osoa errepikatzen du etenaldi labur batekin."],
    C09:["Loop reproduce continuamente. Haz clic derecho para silenciar o reactivar una caja.","Loop spilar samfellt. Hægrismelltu á reit til að slökkva eða kveikja á honum.","Loop moduak etengabe jotzen du. Egin eskuineko klik kutxa isilarazteko edo berraktibatzeko."],
    C10:["Una rejilla tonal permite ajustar las cajas a alturas musicales.","Tónhæðarnet getur bundið reitina við ákveðnar tónhæðir.","Tonu-altueraren saretak kutxak musika-altuera jakinetara egokitu ditzake."],
    C11:["Auto move permite que el micrófono recorra el campo y este suene por sí solo.","Auto move lætur hljóðnemann reika og svæðið spila af sjálfu sér.","Auto move aukerak mikrofonoa noraezean ibiltzen uzten du, eremuak bere kasa jo dezan."],
    C12:["Remuestrea la salida del instrumento y asígnala a una caja.","Endursamplaðu úttak hljóðfærisins og úthlutaðu því á reit.","Berriz lagindu tresnaren irteera eta esleitu kutxa bati."],
    C13:["Guarda el campo como sesión y graba la interpretación en WAV estéreo.","Vistaðu svæðið sem vinnulotu og taktu flutninginn upp í steríó WAV.","Gorde eremua saio gisa eta grabatu emanaldia WAV estereo formatuan."],
    FORMATS:["Disponible en versión autónoma, VST3, LV2 y AU (macOS).","Fæst sem sjálfstætt forrit og sem VST3-, LV2- og AU-viðbætur (AU á macOS).","Aplikazio autonomo gisa eta VST3, LV2 eta AU (macOS) plugin gisa eskuragarri."],
    DOWNLOAD:["Descárgalo en www.ixi-audio.net.","Sæktu forritið á www.ixi-audio.net.","Deskargatu www.ixi-audio.net webgunean."],
}

TITLE='StockSynth — A Spatial Sound Instrument | ixi audio demo'
DESCRIPTION=('StockSynth is a spatial sound instrument by ixi audio. Move a virtual microphone through sixteen sound boxes, explore pitch and stereo position, change playback modes, let the microphone wander and resample the result. A native recreation of an ixi audio instrument first made in 2004. Available as Standalone, VST3, LV2 and AU (macOS).\n\nDownload: https://github.com/enrike/StockSynth/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')

# Field positions use x left-to-right, y bottom-to-top, as native Model.
BOXES=[(.15,.16),(.38,.20),(.63,.14),(.84,.19),
       (.19,.39),(.41,.37),(.62,.42),(.84,.38),
       (.16,.64),(.42,.62),(.66,.65),(.83,.61),
       (.19,.84),(.37,.81),(.62,.86),(.84,.83)]
MIC=(.34,.52)
MOVED=(.50,.46)
FINAL=(.54,.48)
KINDS=[0,1,2,3,1,3,0,2,2,0,3,1,3,2,1,0]

def setup_samples(folder):
    paths=make_library(folder,[('Metallic bell','bell',2.7),('Low uneven pulse','pulse',3.3),
                              ('Air texture','air',3.8),('Irregular crackles','crackle',3.1),
                              ('Second bell','bell2',2.1)])
    state={'app':'StockSynth','version':1,
           'settings':{'masterVolumeDb':-9,'range':150,'mode':'loop','pitchMin':-12,'pitchMax':12,
                       'pitchGrid':'off','pitchOn':True,'panOn':True,'background':'#ffffff',
                       'guides':True,'tooltip':True,'aspect':1.05},
           'samples':sample_refs(paths[:4]),'activeSample':0,'boxes':[
               {'x':x,'y':y,'sample':k,'mute':False} for (x,y),k in zip(BOXES,KINDS)],
           'selected':[],'order':list(range(16)),'mic':{'x':MIC[0],'y':MIC[1],'autoMove':False}}
    layout=folder/'Demo layout.json';layout.write_text(json.dumps(state,indent=2))
    return layout,paths

class Geometry(PanelGeometry):
    panel_height=766
    def point(self,p):
        return round(self.ax+p[0]*self.aw),round(self.ay+(1-p[1])*self.ah)
    def controls(self):
        L,R=self.left,self.right
        P=self.panel
        # InspectorContent::resized, StockSynth v0.2.1; card heights and SessionRow.
        return {'load':P(L+58,110),'range_low':P(L+70,203),'range_high':P(R-52,203),
                'centre':P(L+(R-L-6)/4,253),'auto_on':P(R-19,227),'auto_off':P(R-57,227),
                'stutter':P(L+50+(R-L-50)/6,318),'gap':P(L+50+(R-L-50)/2,318),
                'loop':P(L+50+5*(R-L-50)/6,318),'source':P(R-20,452),
                'threshold_off':P(L+60,479),'record':P((L+R)/2,508),
                'import':P(R-25,574),'save':P(R-76,574),'grid':P(L+90,684),
                **self.top_controls(66)}

class StockSynthRecorder(NativeRecorder):
    app_name='StockSynth';version='v0.2.1';geometry_class=Geometry
    min_height=925;thumbnail_caption=C11;title=TITLE;description=DESCRIPTION;translations=TRANSLATIONS
    def prepare_files(self):
        self.layout,self.samples=setup_samples(self.work/'samples')
        self.mic=MIC

    def glide(self,a,b,duration):
        # Mouse movement, not drag: the native microphone follows the pointer.
        for i in range(1,41):
            f=i/40
            self.move(self.geo.point((a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f)))
            sleep(duration/40)

    def visit(self,*points):
        self.click(self.geo.point(self.mic))
        for p in points:
            self.glide(self.mic,p,2.1);self.mic=p
            self.hold(.55)
        # All final points are empty space: a click on a sound box would select it.
        self.click(self.geo.point(self.mic));sleep(.5)

    def move_box(self,a,b,dur=2.2):
        self.drag(self.geo.point(a),self.geo.point(b),dur)

    def proof(self,state,resampled):
        boxes=state.get('boxes',[]); names=self.names(state)
        if len(boxes)!=16 or any(not 0<=b.get('sample',-1)<len(names) for b in boxes):
            raise RuntimeError('Expected sixteen native sound boxes with samples.')
        if 'Second bell.wav' not in names or names[boxes[10]['sample']]!='Second bell.wav':
            raise RuntimeError('Fresh sample was not assigned to the intended box.')
        if names[boxes[9]['sample']]!=resampled.name:raise RuntimeError('Resample was not assigned to the selected box.')
        if abs(boxes[9]['x']-FINAL[0])>.035 or abs(boxes[9]['y']-FINAL[1])>.10:
            raise RuntimeError('Audible box movement did not take effect.')
        settings=state.get('settings',{})
        if settings.get('mode')!='loop' or settings.get('pitchGrid')!='harmonic' or settings.get('range',0)<210:
            raise RuntimeError('Expected loop mode, harmonic grid and wide range in saved session.')
        if state.get('mic',{}).get('autoMove') or any(b.get('mute') for b in boxes):
            raise RuntimeError('Expected autonomous movement off and all boxes unmuted at outro.')

    def perform(self):
        self.begin('02-title',C02);self.hold(2);self.click(self.geo.point(BOXES[10]));self.ctrl('load');self.choose(self.samples[4]);self.hold(3);self.end_scene()
        self.begin('03-mic',C03);self.visit((.24,.47),(.47,.67),(.70,.56),(.55,.53));self.hold(2);self.end_scene()
        self.begin('04-proximity',C04);self.visit((.43,.57),(.32,.54),(.37,.52));self.hold(2);self.end_scene()
        self.begin('05-position',C05);self.move_box(BOXES[9],(.50,.62));self.hold(2);self.move_box((.50,.62),MOVED);self.hold(4);self.end_scene()
        self.begin('06-range',C06);self.ctrl('range_low');self.hold(3);self.ctrl('range_high');self.hold(4);self.end_scene()
        self.begin('07-stutter',C07);self.ctrl('stutter');self.visit((.62,.55),(.70,.52));self.hold(3);self.end_scene()
        self.begin('08-gaploop',C08);self.ctrl('gap');self.hold(8);self.end_scene()
        self.begin('09-loop',C09);self.ctrl('loop');self.click(self.geo.point(BOXES[10]),3);self.hold(3);self.click(self.geo.point(BOXES[10]),3);self.hold(4);self.end_scene()
        self.begin('10-grid',C10);self.select_combo('grid',3,4);self.move_box(MOVED,FINAL);self.hold(5);self.end_scene()
        self.begin('11-auto',C11);self.ctrl('range_high');self.ctrl('auto_on');self.hold(13);self.ctrl('auto_off');self.ctrl('centre');self.mic=(.5,.5);self.end_scene()
        self.begin('12-resample',C12)
        # Grid can snap final y; select by the preceding drag's selection rather
        # than guessing the snapped position. Centre/auto buttons preserve selection.
        resampled=self.record_resample(6);self.hold(3);self.end_scene()
        self.begin('13-session',C13);state=self.save_native();self.proof(state,resampled);self.record_wav();self.end_scene()
        self.begin('14-formats',FORMATS);self.hold(5);self.end_scene()
        self.begin('15-download',DOWNLOAD);self.hold(5);self.end_scene();self.cues[-1][1]=self.elapsed()

def self_test(folder):
    layout,paths=setup_samples(folder);check_samples(paths)
    state=json.loads(layout.read_text())
    assert len(state['boxes'])==16 and len(state['samples'])==4 and set(KINDS)==set(range(4))
    g=Geometry(259,26,1288,994);g.validate()
    assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in map(g.point,BOXES+[MIC,MOVED,FINAL]))
    assert len(set(BOXES))==16
