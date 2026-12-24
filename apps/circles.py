"""Circles: record the real application using the shared web recorder."""
import json
from engine.web import WebRecorder
from engine.captions import INTRO

C02="Circles is a spatial instrument that mixes sound as its moving circles meet and separate."
C03="Horizontal position controls stereo pan; vertical position controls pitch."
C04="Circles grow as nearby sounds get louder. Reach sets the interaction distance."
C05="The handles set each circle’s direction and speed. Their paths create changing encounters."
C06="Lines, Spectral and Breath create gliding tones, clouds of frequencies and filtered noise."
C07="Pluck and Klang are struck when circles meet, like a string or resonating metal."
C08="The field behaves like a resonant plate. Moving a square changes where its sound excites the plate."
C09="Adjust individual pads, groups of pads, or the whole field at once."
C10="Independent repeat rates create overlapping rhythms. Sync shares a clock, not a single tempo."
C11="Pitch Grid constrains moving pitches; Detune introduces small random deviations."
C12="Scramble rearranges circle positions, pad positions, or both, creating new interactions."
C13="Record the instrument’s output and use the new sample as another sound inside Circles."
C14="Sessions store the arrangement, sound sources and settings so you can return to a situation."
C15="An instrument for live interaction and evolving, self-organising sound."
C16="Explore Circles at www.ixi-audio.net."
TRANSLATIONS={
    INTRO:("ixi audio es un proyecto de software musical experimental e investigación artística.", "ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.", "ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."),
    C02:("Circles es un instrumento espacial que mezcla sonidos cuando sus círculos en movimiento se encuentran y se separan.", "Circles er rýmislegt hljóðfæri sem blandar hljóðum þegar hringirnir mætast og skiljast að.", "Circles tresna espazialak soinuak nahasten ditu mugitzen diren zirkuluak elkartzean eta bereiztean."),
    C03:("La posición horizontal controla el panorama estéreo; la vertical, la altura tonal.", "Lárétt staða stýrir staðsetningu í víðómi; lóðrétt staða tónhæð.", "Posizio horizontalak estereo-panorama kontrolatzen du; bertikalak, tonu-altuera."),
    C04:("Los círculos crecen al aumentar el volumen por proximidad. Reach define la distancia de interacción.", "Hringir stækka þegar hljóðstyrkur eykst vegna nálægðar. Reach stýrir fjarlægð milli þeirra.", "Zirkuluak handitu egiten dira hurbiltasunagatik bolumena igotzean. Reach-ek elkarrekintzaren distantzia zehazten du."),
    C05:("Los tiradores determinan la dirección y velocidad de cada círculo. Sus trayectorias crean encuentros cambiantes.", "Handföngin stýra stefnu og hraða hvers hrings. Ferlar þeirra skapa síbreytileg kynni.", "Heldulekuek zirkulu bakoitzaren norabidea eta abiadura ezartzen dituzte. Ibilbideek topaketa aldakorrak sortzen dituzte."),
    C06:("Lines, Spectral y Breath crean tonos deslizantes, nubes de frecuencias y ruido filtrado.", "Lines, Spectral og Breath skapa rennandi tóna, tíðniský og síaðan hávaða.", "Lines, Spectral eta Breath-ek tonu irristakorrak, maiztasun-hodeiak eta zarata iragazia sortzen dituzte."),
    C07:("Pluck y Klang suenan cuando los círculos se encuentran, como una cuerda pulsada o un metal resonante.", "Pluck og Klang hljóma þegar hringir mætast, líkt og sleginn strengur eða málmur sem ómar.", "Pluck eta Klang zirkuluak elkartzean entzuten dira, pultsatutako hari edo metal erresonante baten antzera."),
    C08:("El campo se comporta como una placa resonante. Mover un cuadrado cambia dónde su sonido excita la placa.", "Sviðið hagar sér eins og ómplata. Þegar ferningur er færður breytist staðurinn þar sem hljóð hans örvar plötuna.", "Eremuak plaka erresonante baten antzera jokatzen du. Karratua mugitzean, haren soinuak plaka kitzikatzen duen lekua aldatzen da."),
    C09:("Ajusta pads individuales, grupos de pads o todo el campo a la vez.", "Stilltu einstaka púða, hópa þeirra eða allt sviðið í einu.", "Doitu pad bakarrak, pad multzoak edo eremu osoa aldi berean."),
    C10:("Las velocidades de repetición independientes crean ritmos superpuestos. Sync comparte un reloj, no un único tempo.", "Óháður endurtekningarhraði skapar rytma sem skarast. Sync samstillir klukku, ekki einn sameiginlegan hraða.", "Errepikapen-abiadura independenteek erritmo gainjarriak sortzen dituzte. Sync-ek erlojua partekatzen du, ez tempo bakarra."),
    C11:("Pitch Grid limita las alturas tonales durante el movimiento; Detune introduce pequeñas desviaciones aleatorias.", "Pitch Grid afmarkar tónhæðir á hreyfingu; Detune bætir við litlum slembifrávikum.", "Pitch Grid-ek mugimenduko tonu-altuerak mugatzen ditu; Detune-k ausazko desbideratze txikiak gehitzen ditu."),
    C12:("Scramble redistribuye los círculos, los cuadrados o ambos, creando nuevas interacciones.", "Scramble endurraðar hringjum, ferningum eða hvoru tveggja og skapar ný samskipti.", "Scramble-k zirkuluen, karratuen edo bien posizioak nahasten ditu, elkarrekintza berriak sortuz."),
    C13:("Graba la salida del instrumento y utiliza la nueva muestra como otro sonido dentro de Circles.", "Taktu upp hljóðfærið og notaðu nýja hljóðsýnið sem hljóð innan Circles.", "Grabatu tresnaren irteera eta erabili lagin berria Circles barruko beste soinu gisa."),
    C14:("Las sesiones guardan la disposición, las fuentes sonoras y los ajustes para recuperar una situación.", "Vinnulotur vista uppsetningu, hljóðgjafa og stillingar svo hægt sé að snúa aftur í stöðuna.", "Saioek antolaketa, soinu-iturriak eta ezarpenak gordetzen dituzte egoera bat berreskuratzeko."),
    C15:("Un instrumento para la interacción en directo y el sonido cambiante que se autoorganiza.", "Hljóðfæri fyrir lifandi samspil og sjálfskipuleggjandi hljóð í sífelldri þróun.", "Zuzeneko elkarrekintzarako eta bere kabuz antolatzen den soinu aldakorrerako tresna."),
    C16:("Explora Circles en www.ixi-audio.net.", "Kannaðu Circles á www.ixi-audio.net.", "Esploratu Circles www.ixi-audio.net webgunean."),
}

class CirclesRecorder(WebRecorder):
    app_name='Circles'
    version='0.2.0'
    url='https://www.ixi-audio.net/'
    title='Circles — Generative Spatial Instrument | ixi audio demo'
    description=('Circles is a spatial musical instrument by ixi audio. Moving circles control pitch, '
                 'stereo position and volume through proximity, while the squares excite a resonant plate. '
                 'Explore evolving textures, six sound sources, independent rhythms, sound resampling and '
                 'sessions. https://github.com/enrike/Circles — https://www.ixi-audio.net/')
    translations=TRANSLATIONS
    thumbnail_caption=C08

    def fold(self, name):
        if not self.page.locator('#'+name+'Body').is_visible():
            self.tap('button[aria-controls="'+name+'Body"]')

    def preset(self, name):
        self.fold('sess')
        options=self.page.locator('#sessionMenu option').evaluate_all(
            '(items)=>items.map(o=>({name:o.textContent,value:o.value}))')
        value=next((x['value'] for x in options if name.lower() in x['name'].lower()),None)
        if value is None:raise RuntimeError('Circles preset not found: '+name)
        # Reload even if this preset is currently shown.
        if self.page.locator('#sessionMenu').input_value()==value:
            self.select('#sessionMenu','-1')
        self.select('#sessionMenu',value)
        self.page.wait_for_function('pads.length >= 2')
        self.hold(.5)

    def knob(self, section, label, value, seconds=1.6):
        self.range('#'+section+' .row:has(label:text-is("'+label+'")) input[type=range]:visible',
                   value, seconds)

    def segment(self, name, label):
        self.tap('#'+name+' button:text-is("'+label+'")')

    def ensure_sound(self):
        # The real master meter is read, not modified. Give encounters time
        # and increase Reach via its actual control only if necessary.
        if not self.page.evaluate('Math.max(meter.l,meter.r)>-48'):
            self.knob('motionSliders','Reach',420)
        self.page.wait_for_function('Math.max(meter.l,meter.r)>-52',timeout=20000)

    def prepare_page(self):
        self.page.wait_for_selector('#play')
        self.preset('Calm')
        self.knob('motionSliders','Reach',320,.5)
        self.range('#vol',.8,.4)
        self.tap('#play')
        self.page.wait_for_function("playing && ac && ac.state==='running'",timeout=25000)
        self.verify_audio_route()
        self.ensure_sound()
        self.deselect()

    def coords(self, index, mode):
        # Read current visible coordinates; all interaction uses the actual mouse.
        return self.page.evaluate("""([i,mode])=>{
            const p=pads[i], r=canvas.getBoundingClientRect();
            const xy=mode==='circle'?circlePx(p):mode==='handle'?handlePx(p):px(p);
            return [r.x+xy[0],r.y+xy[1],r.x,r.y,r.width,r.height];
        }""",[index,mode])

    def deselect(self):
        pt=self.page.evaluate("""()=>{
            const r=canvas.getBoundingClientRect();
            for(let y=24;y<view.h-24;y+=26)for(let x=24;x<view.w-24;x+=26)
                if(!hit(x,y)&&!hitCircle(x,y)&&!hitHandle(x,y))return [r.x+x,r.y+y];
            return null;
        }""")
        if pt is None:raise RuntimeError('No empty Circles field position')
        self.page.mouse.click(*pt)
        self.page.wait_for_function('selectedPads().length===0')

    def pad(self,index):
        self.deselect()
        x,y,*_=self.coords(index,'pad')
        self.page.mouse.click(x,y)
        self.page.wait_for_function('i=>pads[i].selected && selectedPads().length===1',arg=index)
        self.hold(.4)

    def drag_part(self,index,mode,nx,ny):
        if mode=='circle':
            self.segment('freezeSeg','ON')
            self.page.keyboard.down('c')
        try:
            x,y,left,top,w,h=self.coords(index,mode)
            self.page.mouse.move(x,y)
            self.page.mouse.down()
            try:
                for i in range(1,25):
                    f=i/24
                    self.page.mouse.move(x+(left+nx*w-x)*f,y+(top+ny*h-y)*f)
                    self.hold(.045)
            finally:self.page.mouse.up()
            self.hold(.35)
        finally:
            if mode=='circle':
                self.page.keyboard.up('c')
                self.segment('freezeSeg','OFF')

    def source(self,name):
        self.tap('#srcSeg button:has-text("'+name+'")')

    def perform(self):
        self.begin('02-field',C02);self.pad(0);self.hold(5);self.deselect();self.hold(5);self.end_scene()
        self.begin('03-space',C03)
        self.drag_part(0,'circle',.35,.48);self.hold(2)
        self.drag_part(0,'circle',.63,.48);self.hold(2)
        self.drag_part(0,'circle',.63,.25);self.hold(3);self.end_scene()
        self.begin('04-proximity',C04)
        near=self.page.evaluate('()=>[pads[1].x,pads[1].y]')
        self.drag_part(0,'circle',max(.06,min(.94,near[0]+.06)),max(.06,min(.94,near[1])))
        self.hold(2);self.knob('motionSliders','Reach',400);self.hold(2)
        self.drag_part(0,'circle',.08,.82)
        self.knob('motionSliders','Reach',260);self.hold(3);self.end_scene()
        self.begin('05-motion',C05)
        self.drag_part(0,'handle',.28,.6);self.hold(4)
        self.segment('edgeSeg','Wrap');self.hold(3)
        self.segment('edgeSeg','Bounce');self.hold(3);self.end_scene()
        self.begin('06-sources',C06)
        self.pad(0)
        for name in ('Lines','Spectral','Breath'):
            self.source(name);self.hold(4)
        self.end_scene()
        self.begin('07-struck',C07)
        self.source('Pluck');self.hold(6)
        self.source('Klang');self.hold(6);self.end_scene()
        self.begin('08-plate',C08)
        self.drag_part(0,'pad',.32,.73);self.hold(3)
        self.drag_part(0,'pad',.16,.52);self.hold(3)
        self.knob('plateSliders','Amount',.65)
        self.segment('sandSeg','ON');self.hold(4);self.end_scene()
        self.begin('09-pads',C09)
        self.pad(0);self.range('#padVol',-8);self.hold(2)
        self.segment('muteSeg','ON');self.hold(2)
        self.segment('muteSeg','OFF')
        x,y,*_=self.coords(1,'pad')
        self.page.keyboard.down('Shift')
        try:self.page.mouse.click(x,y)
        finally:self.page.keyboard.up('Shift')
        self.hold(2);self.deselect();self.hold(4);self.end_scene()
        self.begin('10-rhythm',C10)
        self.preset('Rhythm');self.hold(8);self.pad(0)
        self.knob('srcRows','Repeat',79);self.hold(3)
        self.segment('syncSeg','ON');self.hold(3)
        self.segment('syncSeg','OFF');self.hold(3);self.end_scene()
        self.begin('11-grid',C11)
        self.preset('Melody');self.fold('set')
        self.select('#gridMenu','3');self.hold(3)
        self.select('#gridMenu','0');self.hold(3)
        self.select('#gridMenu','2');self.pad(0)
        self.knob('srcRows','Detune',18);self.hold(4);self.end_scene()
        self.begin('12-scramble',C12)
        self.deselect();self.tap('#scrCircles');self.hold(4)
        self.tap('#scrPads');self.hold(4)
        self.knob('motionSliders','Reach',360);self.hold(3);self.end_scene()
        self.begin('13-resample',C13)
        self.preset('Calm');self.knob('motionSliders','Reach',400);self.ensure_sound()
        self.pad(0);self.fold('smp')
        self.select('#recSource','1');self.range('#recThr',-61,.4)
        self.segment('intoSeg','ON');self.tap('#recBtn')
        self.page.wait_for_function("sampler.state==='rec'")
        self.hold(7);self.tap('#recBtn')
        self.page.wait_for_function("sampler.state==='idle' && library.some(s=>s.name.startsWith('rec-'))")
        proof=self.page.evaluate("""()=>{
            const s=library.find(s=>s.id===pads[0].sampleId);
            if(!s)return null;
            let peak=0;for(const x of s.data)peak=Math.max(peak,Math.abs(x));
            return {name:s.name,frames:s.data.length,peak,source:pads[0].src};
        }""")
        (self.diagnostic/'resample.json').write_text(json.dumps(proof,indent=2))
        if not proof or proof['source']!=0 or proof['peak']<.001:
            raise RuntimeError('Circles output resample is silent or not assigned to the selected pad.')
        self.page.locator('#sampleMenu').scroll_into_view_if_needed();self.hold(4);self.end_scene()
        self.begin('14-session',C14)
        self.fold('sess')
        with self.page.expect_download() as info:self.tap('#sessSave')
        saved=self.diagnostic/'saved-session.json';info.value.save_as(str(saved))
        data=json.loads(saved.read_text())
        if data.get('app')!='Circles' or not data.get('pads'):
            raise RuntimeError('Invalid Circles session export.')
        self.hold(5);self.end_scene()
        self.begin('15-field-only',C15)
        self.deselect();self.knob('motionSliders','Reach',460);self.ensure_sound();self.tap('#fullBtnTop')
        self.page.wait_for_function("document.getElementById('app').classList.contains('full')")
        self.page.mouse.move(640,350);self.hold(14);self.end_scene()
        self.begin('16-download',C16);self.hold(9);self.end_scene()

def self_test(folder):
    assert len(TRANSLATIONS)==16 and all(len(v)==3 and all(v) for v in TRANSLATIONS.values())
    assert CirclesRecorder.size==(1280,720)
