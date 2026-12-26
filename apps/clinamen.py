"""Clinamen demo for the reference interface documented on 26 Dec 2026."""
import json
from engine.captions import INTRO
from .circles import CirclesRecorder

C02="Clinamen takes its name from the small swerve that makes atoms meet."
C03="A circle’s position sets stereo pan and pitch. Its pad is the sound source."
C04="The closer circles come, the louder they sound. Reach sets the distance at which they interact."
C05="Each arrow sets a circle’s speed and direction. The edges can wrap or reflect its movement."
C06="Catch a travelling circle and throw it. Its new trajectory changes the encounters."
C07="Each pad looks as it sounds: gliding tones, clouds of frequencies or filtered noise."
C08="Pluck and Klang are struck as circles meet. Their changing shapes reflect the sound parameters."
C09="The field is a resonant plate: sound enters at the pad and comes out at its moving circle."
C10="Size, Ring and Damp change the plate’s resonance, from ringing metal to a more muted wood-like sound."
C11="Solo lets you isolate selected pads while all the circles keep moving."
C12="Each struck pad has its own tempo. Sync aligns their clocks without forcing them into the same rhythm."
C13="Pitch Grid shapes melodic movement. Detune adds small unpredictable deviations."
C14="Scramble changes positions; Vectors randomises directions and speeds without moving the pads."
C15="Fold and reorder the control cards to arrange the instrument for live performance."
C16="Record Clinamen’s own output and feed the new sample back into the moving system."
C17="Presets offer starting points. Sessions remember the arrangement, sounds and settings."
C18="Play the field as an instrument, or let its encounters become a composition of their own."
C19="Explore Clinamen at www.ixi-audio.net."
TRANSLATIONS={
    INTRO:("ixi audio es un proyecto de software musical experimental e investigación artística.", "ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.", "ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."),
    C02:("Clinamen toma su nombre del pequeño desvío que hace que los átomos se encuentren.", "Clinamen dregur nafn sitt af litla frávikinu sem fær frumeindir til að mætast.", "Clinamen-ek atomoak elkartzea eragiten duen desbideratze txiki horretatik hartzen du izena."),
    C03:("La posición del círculo determina el panorama estéreo y la altura tonal. Su pad es la fuente sonora.", "Staða hringsins ákvarðar staðsetningu í víðómi og tónhæð. Púðinn er hljóðgjafinn.", "Zirkuluaren posizioak estereo-panorama eta tonu-altuera zehazten ditu. Bere pad-a soinu-iturria da."),
    C04:("Cuanto más se acercan los círculos, más suenan. Reach fija la distancia a la que interactúan.", "Því nær sem hringirnir koma hver öðrum, þeim mun hærra hljóma þeir. Reach stýrir fjarlægðinni sem þeir hafa áhrif í.", "Zirkuluak zenbat eta gehiago hurbildu, orduan eta ozenago entzuten dira. Reach-ek elkarrekintzaren distantzia zehazten du."),
    C05:("Cada flecha determina la velocidad y la dirección de un círculo. Los bordes permiten que reaparezca al otro lado o rebote.", "Hver ör stýrir hraða og stefnu hrings. Við jaðrana fer hann yfir á hina hliðina eða skoppar til baka.", "Gezi bakoitzak zirkuluaren abiadura eta norabidea ezartzen ditu. Ertzetan, beste aldetik ager daiteke edo errebotatu."),
    C06:("Atrapa un círculo en movimiento y lánzalo. Su nueva trayectoria cambia los encuentros.", "Gríptu hring á hreyfingu og kastaðu honum. Ný braut hans breytir því hvaða hringjum hann mætir.", "Harrapatu mugitzen ari den zirkulu bat eta jaurti. Ibilbide berriak topaketak aldatzen ditu."),
    C07:("Cada pad tiene una forma que refleja su sonido: tonos deslizantes, nubes de frecuencias o ruido filtrado.", "Útlit hvers púða endurspeglar hljóð hans: rennandi tónar, tíðniský eða síaður hávaði.", "Pad bakoitzaren formak haren soinua islatzen du: tonu irristakorrak, maiztasun-hodeiak edo zarata iragazia."),
    C08:("Pluck y Klang suenan al encontrarse los círculos. Sus formas cambiantes reflejan los parámetros del sonido.", "Pluck og Klang hljóma þegar hringir mætast. Breytileg lögun þeirra endurspeglar hljóðstillingarnar.", "Pluck eta Klang zirkuluak elkartzean entzuten dira. Haien forma aldakorrek soinu-parametroak islatzen dituzte."),
    C09:("El campo es una placa resonante: el sonido entra por el pad y sale por su círculo en movimiento.", "Sviðið er ómplata: hljóð fer inn við púðann og út við hringinn á hreyfingu.", "Eremua plaka erresonante bat da: soinua pad-etik sartzen da eta mugitzen ari den zirkulutik ateratzen da."),
    C10:("Size, Ring y Damp cambian la resonancia de la placa, desde el metal vibrante hasta un sonido más apagado, parecido a la madera.", "Size, Ring og Damp breyta ómi plötunnar, frá klingjandi málmi til deyfðara hljóðs sem líkist viði.", "Size, Ring eta Damp-ek plakaren erresonantzia aldatzen dute, metal dardaratitik zuraren antzeko soinu motelduagora."),
    C11:("Solo permite aislar los pads seleccionados mientras todos los círculos siguen moviéndose.", "Solo einangrar valda púða á meðan allir hringirnir halda áfram að hreyfast.", "Solo-k hautatutako pad-ak isolatzea ahalbidetzen du, zirkulu guztiek mugitzen jarraitzen duten bitartean."),
    C12:("Cada pad de percusión tiene su propio tempo. Sync sincroniza sus relojes sin imponerles el mismo ritmo.", "Hver ásláttarpúði hefur sinn eigin hraða. Sync samstillir klukkur þeirra án þess að þvinga þá í sama takt.", "Kolpe bidezko pad bakoitzak bere tempoa du. Sync-ek erlojuak sinkronizatzen ditu erritmo bera inposatu gabe."),
    C13:("Pitch Grid moldea el movimiento melódico. Detune añade pequeñas desviaciones imprevisibles.", "Pitch Grid mótar hreyfingu laglínanna. Detune bætir við litlum ófyrirsjáanlegum frávikum.", "Pitch Grid-ek mugimendu melodikoa moldatzen du. Detune-k aurreikusi ezin diren desbideratze txikiak gehitzen ditu."),
    C14:("Scramble cambia las posiciones; Vectors aleatoriza direcciones y velocidades sin mover los pads.", "Scramble breytir staðsetningum; Vectors velur stefnur og hraða af handahófi án þess að færa púðana.", "Scramble-k posizioak aldatzen ditu; Vectors-ek norabideak eta abiadurak ausaz aldatzen ditu pad-ak mugitu gabe."),
    C15:("Pliega y reordena las tarjetas de controles para adaptar el instrumento a la interpretación en directo.", "Felldu stjórnspjöldin saman og endurraðaðu þeim til að laga hljóðfærið að lifandi flutningi.", "Tolestu eta berrantolatu kontrol-txartelak tresna zuzeneko interpretaziora egokitzeko."),
    C16:("Graba la salida del propio Clinamen e introduce la nueva muestra de nuevo en el sistema en movimiento.", "Taktu upp úttak Clinamen og færðu nýja hljóðsýnið aftur inn í kerfið á hreyfingu.", "Grabatu Clinamen-en irteera eta sartu lagin berria berriz mugitzen ari den sisteman."),
    C17:("Los presets ofrecen puntos de partida. Las sesiones recuerdan la disposición, los sonidos y los ajustes.", "Forstillingar bjóða upp á upphafspunkta. Vinnulotur geyma uppsetningu, hljóð og stillingar.", "Preset-ek abiapuntuak eskaintzen dituzte. Saioek antolaketa, soinuak eta ezarpenak gordetzen dituzte."),
    C18:("Toca el campo como un instrumento o deja que sus encuentros se conviertan en una composición propia.", "Spilaðu á sviðið eins og hljóðfæri eða leyfðu samfundum hringjanna að verða að tónverki út af fyrir sig.", "Jo eremua tresna bat bezala, edo utzi haren topaketek berezko konposizio bat sor dezaten."),
    C19:("Explora Clinamen en www.ixi-audio.net.", "Kannaðu Clinamen á www.ixi-audio.net.", "Esploratu Clinamen www.ixi-audio.net webgunean."),
}

class ClinamenRecorder(CirclesRecorder):
    app_name='Clinamen'
    version='0.2.0'
    title='Clinamen — Generative Spatial Instrument | ixi audio demo'
    description=('Clinamen is a spatial musical instrument by ixi audio, named after the small swerve '
                 'that makes atoms meet. Shape evolving sound through movement, proximity, a resonant '
                 'plate, six sound sources, independent rhythms and live resampling. '
                 'https://github.com/enrike/Clinamen — https://www.ixi-audio.net/')
    translations=TRANSLATIONS
    thumbnail_caption=C09

    def prepare_page(self):
        self.page.wait_for_function("typeof APP !== 'undefined' && APP === 'Clinamen'")
        super().prepare_page()

    def knob(self,section,label,value,seconds=1.6):
        # The new Reach slider has a logarithmic 0..1 UI range, not 40..600.
        self.fold({'motionSliders':'motion','plateSliders':'plate','srcRows':'src'}[section])
        if section=='motionSliders' and label=='Reach':
            value=self.page.evaluate('(v)=>REACH_SCALE.place(v)',value)
        super().knob(section,label,value,seconds)

    def segment(self,name,label):
        card={'freezeSeg':'motion','edgeSeg':'motion','soloSeg':'pad','muteSeg':'pad',
              'sandSeg':'plate','syncSeg':'src','intoSeg':'smp'}[name]
        self.fold(card)
        super().segment(name,label)

    def source(self,name):
        self.fold('src')
        super().source(name)

    def rpm(self,bpm):
        self.knob('srcRows','Repeat',self.page.evaluate('(v)=>BPM_SLIDER.place(v/60)',bpm))

    def drag_part(self,index,mode,nx,ny,throw=False):
        # A controlled drag pauses before release; a throw releases while
        # still moving. Freeze only for catching a moving centre reliably.
        if mode=='circle':
            self.segment('freezeSeg','ON')
            self.page.keyboard.down('c')
        try:
            x,y,left,top,w,h=self.coords(index,mode)
            self.page.mouse.move(x,y);self.page.mouse.down()
            try:
                for i in range(1,25):
                    f=i/24
                    self.page.mouse.move(x+(left+nx*w-x)*f,y+(top+ny*h-y)*f)
                    self.hold(.012 if throw else .045)
                if not throw:self.hold(.15)
            finally:self.page.mouse.up()
            self.hold(.25)
        finally:
            if mode=='circle':
                self.page.keyboard.up('c')
                self.segment('freezeSeg','OFF')

    def reorder_cards(self):
        for name in ('pad','src'):
            self.fold(name)
            self.tap('button[aria-controls="'+name+'Body"]')
        self.page.locator('#panel').evaluate('(e)=>e.scrollTop=0')
        grip=self.page.locator('[data-card="src"] .grip')
        grip.scroll_into_view_if_needed()
        a=grip.bounding_box()
        b=self.page.locator('[data-card="pad"]').bounding_box()
        if not a or not b:raise RuntimeError('Clinamen card grips are not visible.')
        x=a['x']+a['width']/2;y=a['y']+a['height']/2
        target=b['y']+min(8,b['height']/4)
        self.page.mouse.move(x,y);self.page.mouse.down()
        try:
            self.page.mouse.move(x,target,steps=16);self.hold(.35)
        finally:self.page.mouse.up()
        self.page.wait_for_function("cardOrder().indexOf('src') < cardOrder().indexOf('pad')",timeout=6000)
        self.hold(2)
        self.fold('pad');self.fold('src')

    def perform(self):
        self.begin('02-swerve',C02);self.pad(0);self.hold(5);self.deselect();self.hold(5);self.end_scene()
        self.begin('03-space',C03)
        self.drag_part(0,'circle',.35,.48);self.hold(2)
        self.drag_part(0,'circle',.63,.48);self.hold(2)
        self.drag_part(0,'circle',.63,.25);self.hold(2);self.end_scene()
        self.begin('04-reach',C04)
        near=self.page.evaluate('()=>[pads[1].x,pads[1].y]')
        self.drag_part(0,'circle',max(.06,min(.94,near[0]+.06)),max(.06,min(.94,near[1])))
        self.hold(2);self.knob('motionSliders','Reach',370);self.hold(2)
        self.drag_part(0,'circle',.08,.82)
        self.knob('motionSliders','Reach',240);self.hold(2);self.end_scene()
        self.begin('05-vectors',C05)
        self.drag_part(0,'handle',.28,.6);self.hold(2)
        self.knob('motionSliders','Speed',1.25);self.segment('edgeSeg','Wrap');self.hold(3)
        self.segment('edgeSeg','Bounce');self.knob('motionSliders','Speed',.85);self.hold(2);self.end_scene()
        self.begin('06-throw',C06)
        self.pad(0)
        self.drag_part(0,'circle',.68,.37,throw=True);self.hold(7);self.end_scene()
        self.begin('07-sources',C07)
        self.pad(0);self.source('Lines');self.knob('srcRows','Tone',.7);self.hold(3)
        self.source('Spectral');self.hold(4)
        self.source('Breath');self.knob('srcRows','Shimmer',.7);self.hold(4);self.end_scene()
        self.begin('08-struck',C08)
        self.source('Pluck');self.knob('srcRows','Brightness',.8);self.rpm(83);self.hold(4)
        self.source('Klang');self.knob('srcRows','Partials',11);self.rpm(67);self.hold(5);self.end_scene()
        self.begin('09-plate',C09)
        self.pad(1);self.source('Lines');self.segment('soloSeg','ON')
        self.knob('motionSliders','Reach',410);self.ensure_sound()
        self.knob('plateSliders','Amount',.84);self.drag_part(1,'pad',.3,.73);self.hold(4)
        self.drag_part(1,'pad',.76,.25);self.hold(4);self.end_scene()
        self.begin('10-material',C10)
        self.knob('plateSliders','Size',.40);self.knob('plateSliders','Ring',.82)
        self.knob('plateSliders','Damp',.08);self.hold(4)
        self.knob('plateSliders','Damp',.88);self.hold(4)
        self.segment('sandSeg','ON');self.segment('soloSeg','OFF')
        self.knob('plateSliders','Damp',.48);self.knob('plateSliders','Amount',.5);self.hold(2);self.end_scene()
        self.begin('11-solo',C11)
        self.pad(0);self.segment('soloSeg','ON');self.hold(2)
        x,y,*_=self.coords(1,'pad')
        self.page.keyboard.down('Shift')
        try:self.page.mouse.click(x,y)
        finally:self.page.keyboard.up('Shift')
        self.hold(4);self.segment('soloSeg','OFF');self.deselect();self.hold(3);self.end_scene()
        self.begin('12-rhythm',C12)
        self.preset('Rhythm');self.hold(7);self.pad(0);self.rpm(83);self.segment('syncSeg','ON')
        self.pad(1);self.rpm(137);self.segment('syncSeg','ON');self.hold(6)
        self.segment('syncSeg','OFF');self.hold(5);self.end_scene()
        self.begin('13-pitch',C13)
        self.preset('Melody');self.fold('set')
        self.select('#gridMenu','3');self.hold(3)
        self.select('#gridMenu','0');self.hold(3)
        self.select('#gridMenu','2')
        options=self.page.locator('#scaleMenu option').evaluate_all('(xs)=>xs.map(o=>({name:o.textContent,value:o.value}))')
        pelog=next((x['value'] for x in options if 'pelog' in x['name'].lower()),None)
        if pelog is not None:self.select('#scaleMenu',pelog)
        self.pad(0);self.knob('srcRows','Detune',24);self.hold(5);self.end_scene()
        self.begin('14-scramble',C14)
        self.deselect();self.fold('ctl');self.tap('#scrCircles');self.hold(3)
        self.tap('#scrPads');self.hold(3)
        self.knob('motionSliders','Speed',.8);self.knob('motionSliders','Reach',350)
        self.tap('#scrVectors');self.hold(5);self.end_scene()
        self.begin('15-panel',C15)
        self.reorder_cards();self.hold(5);self.end_scene()
        self.begin('16-resample',C16)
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
            raise RuntimeError('Clinamen output resample is silent or not assigned to the selected pad.')
        self.fold('src');self.page.locator('#region').scroll_into_view_if_needed();self.hold(4);self.end_scene()
        self.begin('17-session',C17)
        self.fold('sess')
        with self.page.expect_download() as info:self.tap('#sessSave')
        saved=self.diagnostic/'saved-session.json';info.value.save_as(str(saved))
        data=json.loads(saved.read_text())
        if data.get('app')!='Clinamen' or not data.get('pads'):
            raise RuntimeError('Invalid Clinamen session export.')
        self.hold(5);self.end_scene()
        self.begin('18-field-only',C18)
        self.deselect();self.knob('motionSliders','Reach',400);self.ensure_sound();self.tap('#fullBtnTop')
        self.page.wait_for_function("document.getElementById('app').classList.contains('full')")
        self.page.mouse.move(640,350);self.hold(15);self.end_scene()
        self.begin('19-outro',C19);self.hold(9);self.end_scene()


def self_test(folder):
    assert len(TRANSLATIONS)==19 and all(len(v)==3 and all(v) for v in TRANSLATIONS.values())
    assert ClinamenRecorder.size==(1280,720)
