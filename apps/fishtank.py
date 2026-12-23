"""FishTank online — record the real desktop Canvas and Web Audio."""
from engine.captions import INTRO
from engine.web import WebRecorder
C02="FishTank 3.0 — a generative audiovisual instrument originally created in 2001."
C03="Moving polygons excite resonances when they collide."
C04="Change the number and size of objects to reshape the sound field."
C05="Motion, rotation and orbit change the visual and acoustic behaviour."
C06="The dominant colour changes the spectrum; the background changes the reverb."
C07="Trails leave traces on screen and introduce stereo echoes."
C08="Objects also excite resonances when they pass close to one another."
C09="Share generates a link and a session code for the current situation."
C_RANDOM="Random creates a new audiovisual situation instantly."
C_LOAD="Paste a saved code or link and press Load to restore that situation."
C_MORPH="Morph gradually transforms the current situation into a random one (30 s to 5 min)."
C_TARGET="Morph into smoothly approaches a situation specified by a saved code or link."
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
    C08:["Los objetos también excitan resonancias al pasar cerca unos de otros.","Hlutirnir örva einnig ómun þegar þeir fara nálægt hver öðrum.","Objektuek elkarrengandik hurbil igarotzean ere erresonantziak pizten dituzte."],
    C09:["Share genera un enlace y un código de sesión para la situación actual.","Share býr til vefslóð og lotukóða fyrir núverandi stöðu.","Share botoiak uneko egoeraren esteka eta saio-kodea sortzen ditu."],
    C_RANDOM:["Random crea al instante una nueva situación audiovisual.","Random býr samstundis til nýja hljóð- og myndræna stöðu.","Random botoiak berehala ikus-entzunezko egoera berri bat sortzen du."],
    C_LOAD:["Pega un código o enlace guardado y pulsa Load para restaurar esa situación.","Límdu inn vistaðan kóða eða vefslóð og ýttu á Load til að endurheimta stöðuna.","Itsatsi gordetako kode edo esteka bat eta sakatu Load egoera berreskuratzeko."],
    C_MORPH:["Morph transforma gradualmente la situación en otra aleatoria (de 30 s a 5 min).","Morph breytir stöðunni smám saman í aðra af handahófi (30 sek. til 5 mín.).","Morph botoiak egoera pixkanaka ausazko beste egoera batera eraldatzen du (30 s-tik 5 min-ra)."],
    C_TARGET:["Morph into transforma suavemente la situación hacia otra definida por un código o enlace.","Morph into færir stöðuna smám saman í átt að stöðu sem vistuð vefslóð eða kóði skilgreinir.","Morph into botoiak egoera pixkanaka gordetako kode edo esteka batek zehaztutako egoerara hurbiltzen du."],
    C10:["Deja que el sistema evolucione sin intervenir más.","Leyfðu kerfinu að þróast án frekari íhlutunar.","Utzi sistemari bere kabuz garatzen."],
    C11:["Usa FishTank en línea desde el navegador. No requiere instalación.","Notaðu FishTank á netinu í vafranum. Engrar uppsetningar er þörf.","Erabili FishTank sarean, arakatzailean. Ez du instalaziorik behar."],
    C12:["enrike.ixi-audio.net/FishTank","enrike.ixi-audio.net/FishTank","enrike.ixi-audio.net/FishTank"],
}


class FishTankRecorder(WebRecorder):
    app_name='FishTank';version='online 3.0';url='https://enrike.ixi-audio.net/FishTank/'
    title='FishTank 3.0 — Generative Audiovisual Instrument | ixi audio'
    description=('FishTank is a generative audiovisual instrument originally created in 2001 and revived in HTML5 and JavaScript. Explore the resonances of moving polygons, colour, stereo reverb, visual trails, randomization, gradual morphing and shareable, restorable situations. Actual browser output.\n\nPlay online: https://enrike.ixi-audio.net/FishTank/\nSource: https://github.com/enrike/FishTank\n')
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

    def open_share(self):
        self.reveal();self.tap('#shareSituation')
        self.page.locator('#situationDialog').wait_for(state='visible')
        code=self.page.locator('#situationCode').input_value()
        link=self.page.locator('#situationLink').input_value()
        if not code.startswith(('FT1-','FT2-','FT3-')) or not link.endswith('#'+code):
            raise RuntimeError('FishTank did not create its native session code and share URL.')
        return code,link

    def restore(self,code,button='#applySituation'):
        self.open_share()
        self.page.locator('#restoreCode').fill(code)
        self.hold(2);self.tap(button)
        self.page.locator('#situationDialog').wait_for(state='hidden')

    def stop_morph(self):
        if self.page.locator('#morphSituation').get_attribute('aria-pressed')=='true':
            self.reveal();self.tap('#morphSituation')
        self.page.locator('#morphStatus').wait_for(state='hidden')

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
        self.begin('08-proximity',C08);self.hold(12);self.end_scene()
        self.begin('09-share',C09)
        code,link=self.open_share()
        (self.diagnostic/'session-code.txt').write_text(code,encoding='utf-8')
        (self.diagnostic/'session-url.txt').write_text(link,encoding='utf-8')
        self.hold(6);self.tap('#closeSituation');self.end_scene()
        self.begin('10-random',C_RANDOM);self.reveal();self.tap('#randomize');self.hold(8);self.end_scene()
        self.begin('11-morph-into',C_TARGET);self.restore(link,'#morphIntoSituation')
        self.page.locator('#morphStatus').wait_for(state='visible')
        self.hold(20);self.end_scene()
        self.stop_morph()
        self.begin('12-restore',C_LOAD);self.restore(code);self.hold(7);self.end_scene()
        self.begin('13-morph',C_MORPH);self.reveal();self.tap('#morphSituation')
        self.page.locator('#morphStatus').wait_for(state='visible')
        self.hold(20);self.end_scene()
        self.stop_morph()
        # Restore the known audible situation before the final listening passage.
        self.begin('14-restore-for-outro',C_LOAD);self.restore(code);self.hold(3);self.end_scene()
        self.begin('15-listen',C10);self.hold(11);self.end_scene()
        self.begin('16-online',C11);self.hold(7);self.end_scene()
        self.begin('17-link',C12);self.hold(5);self.end_scene();self.cues[-1][1]=self.elapsed()

def self_test(folder):
    assert FishTankRecorder.size==(1280,720) and not FishTankRecorder.mobile
    assert FishTankRecorder.url.startswith('https://')
