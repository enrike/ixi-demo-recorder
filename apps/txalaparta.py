"""Txalaparta online — portrait mobile viewport, optional multilingual subtitles, instrument audio only."""
from engine.captions import INTRO
from engine.web import WebRecorder
import json
C02="Txalaparta — an interactive musical partner for the txalaparta."
C03="The app listens through the microphone and replies to your phrases."
C04="In this demo we use the built-in virtual player in direct mode."
C05="Red marks are the player's hits; blue marks are the machine's answers."
C06="The machine follows the tempo and responds half a bar later."
C07="Change the playing style: leave silences and try irregular phrases."
C08="Imitation is one way of answering the player's phrases."
C09="In Intention mode, the machine can make its own proposals."
C10="The machine learns phrases as you play; memory mode uses what it has learnt."
C11="You can also use Txalaparta in your mobile browser."
C12="enrike.ixi-audio.net/Txalaparta"
TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["Txalaparta — compañero musical interactivo para la txalaparta.","Txalaparta — gagnvirkur tónlistarfélagi fyrir txalaparta.","Txalaparta — txalaparta jotzeko musika-bidelagun interaktiboa."],
    C03:["La aplicación escucha por el micrófono y responde a tus frases.","Forritið hlustar í gegnum hljóðnemann og svarar hendingum þínum.","Aplikazioak mikrofonoaren bidez entzuten du eta zure esaldiei erantzuten die."],
    C04:["En esta demostración usamos el intérprete virtual integrado en modo directo.","Í þessari sýnikennslu notum við innbyggðan sýndarspilara í beinni stillingu.","Demo honetan txalapartari birtuala erabiliko dugu, zuzeneko moduan."],
    C05:["Las marcas rojas son los golpes del intérprete; las azules, las respuestas de la máquina.","Rauð merki eru slög spilarans; blá merki svör vélarinnar.","Marka gorriak txalapartariaren kolpeak dira; urdinak, makinaren erantzunak."],
    C06:["La máquina sigue el tempo y responde medio compás después.","Vélin fylgir hraðanum og svarar hálfum takti síðar.","Makinak tempoari jarraitzen dio eta konpas erdi geroago erantzuten du."],
    C07:["Cambia el estilo: deja silencios y prueba frases irregulares.","Breyttu leikstíl: skildu eftir þagnir og prófaðu óreglulegar hendingar.","Aldatu jotzeko estiloa: utzi hutsuneak eta probatu esaldi irregularrak."],
    C08:["La imitación es una forma de responder a las frases del intérprete.","Eftirlíking er ein leið til að svara hendingum spilarans.","Imitazioa txalapartariaren esaldiei erantzuteko modu bat da."],
    C09:["En el modo Intención, la máquina puede hacer sus propias propuestas.","Í ásetningsstillingu getur vélin komið með eigin tillögur.","Asmoa moduan, makinak bere proposamenak egin ditzake."],
    C10:["La máquina aprende frases mientras tocas; el modo memoria utiliza lo aprendido.","Vélin lærir hendingar meðan þú spilar; minnisstillingin nýtir það sem lærst hefur.","Makinak esaldiak ikasten ditu jotzen ari zaren bitartean; memoria moduak ikasitakoa erabiltzen du."],
    C11:["También puedes usar Txalaparta en el navegador de tu móvil.","Þú getur einnig notað Txalaparta í vafranum í símanum.","Txalaparta mugikorreko arakatzailean ere erabil dezakezu."],
    C12:["enrike.ixi-audio.net/Txalaparta","enrike.ixi-audio.net/Txalaparta","enrike.ixi-audio.net/Txalaparta"],
}


class TxalapartaRecorder(WebRecorder):
    app_name='Txalaparta';version='online';url='https://enrike.ixi-audio.net/Txalaparta/'
    mobile=True;size=(390,844);baked_language='eu';voiceover=False
    title='Txalaparta — Txalapartari birtuala | ixi audio'
    description=('Txalaparta: zure esaldiak entzun, ikasi eta erantzuten dituen web-aplikazioa. Demo honetan mugikorraren pantaila emulatua eta aplikazioaren txalapartari birtuala erabiltzen dira, zuzeneko moduan.\n\nTxalaparta listens, learns and replies to your phrases. This demo uses a mobile browser emulation and the built-in virtual player in direct mode, not a physical microphone.\n\nhttps://enrike.ixi-audio.net/Txalaparta/\nhttps://github.com/enrike/Txalaparta\n')
    translations=TRANSLATIONS;thumbnail_caption=C06

    def prepare_page(self):
        self.page.locator('#bStart').wait_for(state='visible')
        self.select('#pLang','eu')
        self.page.wait_for_function("document.documentElement.lang === 'eu'")

    def proof(self):
        result=self.page.evaluate("""() => ({human:TxalaApp.LOG.human.length,
                    machine:TxalaApp.LOG.machine.length,marks:TxalaApp.LOG.marks.length,
                    lang:document.documentElement.lang,mode:TxalaApp.S.mode,
                    learning:TxalaApp.S.learning,direct:TxalaApp.S.vDirect,
                    set:TxalaApp.setName})""")
        (self.diagnostic/'txalaparta-performance.json').write_text(json.dumps(result,indent=2))
        if result['human']<4 or result['machine']<2 or result['lang']!='eu' or not result['direct']:
            raise RuntimeError('Txalaparta did not detect and answer the virtual player; inspect diagnostics.')

    def perform(self):
        self.begin('02-start',C02);self.tap('#bStart');self.page.locator('#start').wait_for(state='hidden',timeout=45000)
        self.page.wait_for_function("window.TxalaApp && TxalaApp.ctx && TxalaApp.ctx.state === 'running' && TxalaApp.setName",timeout=45000)
        self.hold(4);self.end_scene()
        self.begin('03-listen',C03);self.scroll_top();self.hold(6);self.end_scene()
        self.begin('04-virtual-player',C04);self.page.keyboard.press('Shift+V')
        self.page.locator('#vpCard').wait_for(state='visible')
        self.select('#vStyle','steady')
        if not self.page.locator('#vDirect').is_checked():self.tap('#vDirect')
        self.tap('#bVP');self.verify_audio_route();self.scroll_top()
        self.page.wait_for_function("TxalaApp.LOG.human.length >= 4 && TxalaApp.LOG.machine.length >= 2",timeout=45000)
        self.hold(2);self.end_scene()
        self.begin('05-score',C05);self.hold(10);self.end_scene()
        self.begin('06-tempo',C06);self.range('#vBpm',78,1.8);self.scroll_top();self.hold(10);self.end_scene()
        self.begin('07-style',C07);self.select('#vStyle','varied');self.scroll_top();self.hold(11);self.end_scene()
        self.begin('08-imitation',C08);self.select('#pMode','imitation');self.scroll_top();self.hold(11);self.end_scene()
        self.begin('09-intention',C09);self.select('#pMode','intent');self.range('#pInit',.8);self.scroll_top();self.hold(11);self.end_scene()
        self.begin('10-memory',C10);self.select('#pMode','markov1');self.page.locator('#memInfo').scroll_into_view_if_needed();self.hold(4);self.scroll_top();self.hold(10);self.proof();self.end_scene()
        self.begin('11-online',C11);self.hold(7);self.end_scene()
        self.begin('12-link',C12);self.hold(6);self.end_scene();self.cues[-1][1]=self.elapsed()

def self_test(folder):
    assert TxalapartaRecorder.size==(390,844) and TxalapartaRecorder.mobile
    assert TxalapartaRecorder.baked_language=='eu' and TxalapartaRecorder.url.startswith('https://')

    # The physical Chromium window is larger than the mobile viewport. Ensure
    # the recorder can locate an offset, exact-size viewport before capture.
    sw,sh=TxalapartaRecorder.screen_size();w,h=TxalapartaRecorder.size
    colour=(41,237,177);bg=bytes((15,18,24));x,y=60,85
    assert sw>=x+w and sh>=y+h
    rows=[bg*sw for _ in range(sh)]
    rows[y:y+h]=[bg*x+bytes(colour)*w+bg*(sw-x-w)]*h
    assert TxalapartaRecorder.locate_colour_rect(b''.join(rows),(sw,sh),(w,h),colour)==(x,y)
