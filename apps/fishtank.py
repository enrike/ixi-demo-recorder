"""FishTank online — record the real desktop Canvas and Web Audio."""
from engine.captions import INTRO
from engine.web import WebRecorder
C02="FishTank 3.0 — a generative audiovisual instrument originally created in 2001."
C03="Moving polygons excite resonances when they collide."
C04="Change the number and size of objects to reshape the sound field."
C05="Motion, rotation and orbit change the visual and acoustic behaviour."
C06="The dominant colour changes the spectrum; the background changes the reverb."
C07="Trails leave traces on screen and introduce stereo echoes."
C08="Adjust harmonicity and decay to change the resonant sound."
C09="A situation can be shared as a URL or restored from a session code."
C10="Let the system evolve without further intervention."
C11="Play FishTank online in your browser. No installation required."
C12="enrike.ixi-audio.net/FishTank"
TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["FishTank 3.0 — instrumento audiovisual generativo de 2001.","FishTank 3.0 — skapandi hljóð- og myndhljóðfæri frá 2001.","FishTank 3.0 — 2001eko ikus-entzunezko tresna generatiboa."],
    C03:["Los polígonos en movimiento excitan resonancias al colisionar.","Marghyrningar á hreyfingu örva ómun þegar þeir rekast saman.","Mugitzen diren poligonoek erresonantziak pizten dituzte talka egitean."],
    C04:["Modifica el número y tamaño de los objetos para transformar el campo sonoro.","Breyttu fjölda og stærð hluta til að móta hljóðsviðið.","Aldatu objektuen kopurua eta tamaina soinu-eremua moldatzeko."],
    C05:["El movimiento, la rotación y la órbita cambian el comportamiento visual y acústico.","Hreyfing, snúningur og braut breyta sjónrænum og hljóðrænum eiginleikum.","Mugimenduak, biraketak eta orbitak portaera bisuala eta akustikoa aldatzen dute."],
    C06:["El color dominante modifica el espectro y el fondo modifica la reverberación.","Ráðandi litur breytir tíðnirófinu; bakgrunnurinn breytir endurómun.","Kolore nagusiak espektroa aldatzen du; atzealdeak erreberberazioa."],
    C07:["Las estelas dejan trazos en pantalla e introducen ecos estéreo.","Slóðir skilja eftir sig för á skjánum og bæta við steríóbergi.","Arrastoek markak uzten dituzte pantailan eta estereo-oihartzunak gehitzen dituzte."],
    C08:["Ajusta la armonicidad y el decaimiento para cambiar el sonido resonante.","Stilltu samhljómun og deyfingu til að breyta ómuninni.","Doitu harmonikotasuna eta desintegrazioa soinu erresonantea aldatzeko."],
    C09:["Una situación se puede compartir mediante una URL o restaurar con un código.","Hægt er að deila stöðu með vefslóð eða endurheimta hana með kóða.","Egoera bat URL baten bidez partekatu edo saio-kode batekin berreskura daiteke."],
    C10:["Deja que el sistema evolucione sin intervenir más.","Leyfðu kerfinu að þróast án frekari íhlutunar.","Utzi sistemari bere kabuz garatzen."],
    C11:["Usa FishTank en línea desde el navegador. No requiere instalación.","Notaðu FishTank á netinu í vafranum. Engrar uppsetningar er þörf.","Erabili FishTank sarean, arakatzailean. Ez du instalaziorik behar."],
    C12:["enrike.ixi-audio.net/FishTank","enrike.ixi-audio.net/FishTank","enrike.ixi-audio.net/FishTank"],
}


class FishTankRecorder(WebRecorder):
    app_name='FishTank';version='online 3.0';url='https://enrike.ixi-audio.net/FishTank/'
    title='FishTank 3.0 — Generative Audiovisual Instrument | ixi audio'
    description=('FishTank is a generative audiovisual instrument originally created in 2001 and revived in HTML5 and JavaScript. Explore the resonances of moving polygons, colour, stereo reverb, visual trails and shareable situations. Actual browser output.\n\nPlay online: https://enrike.ixi-audio.net/FishTank/\nSource: https://github.com/enrike/FishTank\n')
    translations=TRANSLATIONS;thumbnail_caption=C10

    def prepare_page(self):
        self.page.locator('#start').wait_for(state='visible')

    def reveal(self):
        if self.page.evaluate("document.querySelector('#panel').hidden || document.querySelector('#panel').classList.contains('ui-idle')"):
            self.page.mouse.click(25,25);self.hold(.3)
        if self.page.evaluate("document.querySelector('#panel').hidden || document.querySelector('#panel').classList.contains('ui-idle')"):
            raise RuntimeError('FishTank controls did not reappear.')

    def slider(self,selector,value,seconds=1.6):
        self.reveal();self.range(selector,value,seconds)

    def colour(self,selector,hex_colour):
        self.reveal();self.tap(selector)
        self.page.locator('#colourHex').fill(hex_colour)
        self.page.locator('#colourHex').press('Enter')
        self.tap('#closeColour');self.hold(.5)

    def perform(self):
        self.begin('02-start',C02);self.tap('#start');self.page.locator('#help').wait_for(state='hidden')
        # Make the demonstration reliably audible without randomizing into a quiet scene.
        self.slider('#num',60);self.slider('#size',40);self.slider('#movement',100)
        self.reveal()
        if self.page.locator('#audioEnable').get_attribute('aria-pressed')!='true':self.tap('#audioEnable')
        self.verify_audio_route();self.hold(4);self.end_scene()
        self.begin('03-resonances',C03);self.hold(9);self.end_scene()
        self.begin('04-population',C04);self.slider('#num',125,3);self.slider('#size',24,2.4);self.hold(6);self.end_scene()
        self.begin('05-motion',C05);self.slider('#movement',65,2);self.slider('#orbit',11,2);self.slider('#rotation',12,2);self.hold(5);self.end_scene()
        self.begin('06-colour',C06);self.colour('#dom','#416dc6');self.hold(3);self.colour('#bg','#e1b46c');self.hold(5);self.end_scene()
        self.begin('07-trails',C07);self.reveal()
        if not self.page.locator('#trails').is_checked():self.tap('#trailsLabel')
        self.slider('#trailDuration',690,2.8);self.slider('#opacity',36,2);self.hold(7);self.end_scene()
        self.begin('08-sound',C08);self.reveal()
        for _ in range(4):self.page.keyboard.press('s');self.hold(.1)
        self.page.locator('#audioPanel').wait_for(state='visible')
        self.range('#audio-harmonicity',62,2.5);self.reveal();self.range('#audio-decay',3.4,2);self.hold(3)
        if self.page.locator('#audioPanel').is_visible():self.tap('#audioClose')
        self.end_scene()
        self.begin('09-share',C09);self.reveal();self.tap('#shareSituation')
        code=self.page.locator('#situationCode').input_value()
        if not code.startswith(('FT1-','FT2-','FT3-')):raise RuntimeError('FishTank did not create its native session code.')
        (self.diagnostic/'session-code.txt').write_text(code,encoding='utf-8')
        self.hold(3);self.tap('#closeSituation');self.end_scene()
        self.begin('10-listen',C10);self.hold(11);self.end_scene()
        self.begin('11-online',C11);self.hold(7);self.end_scene()
        self.begin('12-link',C12);self.hold(5);self.end_scene();self.cues[-1][1]=self.elapsed()

def self_test(folder):
    assert FishTankRecorder.size==(1280,720) and not FishTankRecorder.mobile
    assert FishTankRecorder.url.startswith('https://')
