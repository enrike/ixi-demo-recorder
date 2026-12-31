"""Historical introduction to ixi audio: record the actual website, not a reconstruction."""
from __future__ import annotations
import json, math
from pathlib import Path
from urllib.parse import urljoin
from engine.captions import INTRO, media_duration, HISTORY_URL_MARGIN
from engine.util import run, output
from engine.web import WebRecorder
from engine.history_site import site_content, goto, navigate_body, scroll_content, highlight_content, remember_view, show_remembered_view
from engine.history_policy import write_history_policy

C02="ixi audio began in London in 2000, founded by Enrike Hurtado and Thor Magnusson."
C02B="Soon afterwards, David Bausola joined the collective, helping shape its identity and website, promote its work and organise its first three-month artistic residency at The Media Centre in Huddersfield in 2002."
BAUSOLA_DESCRIPTION="David Bausola joined shortly afterwards, helping shape ixi’s identity and website, promote its work and organise its first artistic residency at The Media Centre in Huddersfield in 2002."
C03="The early laptop music scene inspired a search for new ways to play computers."
C04="Instead of copying existing instruments, ixi explored graphics, movement and sound as instruments."
C05="From 2001 onwards, experimental tools such as Lauki, SpinDrum and Slicer appeared."
C06="We gave many workshops at universities and art institutions, linking software development to artistic practice through installations and concerts."
C07="ixiQuarks brought instruments, synthesis and effects together in SuperCollider."
C08="ixi lang explored live coding: writing and changing musical processes while performing."
C09="In the Backyard we shared our OSC libraries and tools for Python, Pure Data and SuperCollider, helping many people create sonic and visual experiments. The netlabel released music."
C10="Enrike went on to research the Basque txalaparta through generative music and software."
C11="His work includes experimental music, sound art, teaching and collaborations, including with Ibon RG."
C12="Thor developed live coding systems such as the Threnoscope and published Sonic Writing in 2019."
C13="His research at Sussex and the University of Iceland also explores creative AI and intelligent instruments."
C14="In 2026, the oldest applications began to return in new and expanded versions."
C15="The renewed instruments are available on Windows, macOS and Linux, as standalone apps and VST3, LV2 or AU plug-ins."
C16="Slicer, Lauki, SpinDrum, StockSynth and GrainBox are available in experimental new builds."
C17="Classic web ports preserve earlier interfaces and ideas for research and experimentation."
C18="ixi lang and other musical experiments can now be explored directly in a modern browser."
C19="The archive retains its original visual identity and historical material, including old references."
C20="Twenty-five years after the first tools, the question remains: what else can a musical instrument be?"
C21="Explore the software and its history at www.ixi-audio.net."

TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["ixi audio nació en Londres en 2000, fundado por Enrike Hurtado y Thor Magnusson.","ixi audio varð til í London árið 2000, stofnað af Enrike Hurtado og Thor Magnusson.","ixi audio Londresen sortu zuten 2000. urtean Enrike Hurtadok eta Thor Magnusson-ek."],
    C02B:["Poco después se incorporó al colectivo David Bausola, quien contribuyó a definir su identidad, desarrollar su web, difundir su trabajo y organizar su primera residencia artística, de tres meses, en The Media Centre de Huddersfield en 2002.","Skömmu síðar gekk David Bausola til liðs við hópinn og tók þátt í að móta ásýnd hans og vefsíðu, kynna verk hans og skipuleggja fyrstu þriggja mánaða vinnudvöl hópsins í The Media Centre í Huddersfield árið 2002.","Handik gutxira David Bausola elkartu zen kolektibora, haren nortasuna eta webgunea garatzen, lana zabaltzen eta lehen hiru hilabeteko egonaldi artistikoa antolatzen laguntzeko, Huddersfieldeko The Media Centre-n, 2002an."],
    C03:["La escena de música con portátiles de aquella época inspiró la búsqueda de nuevas formas de tocar el ordenador.","Tölvutónlistarsenan á þessum árum vakti leit að nýjum leiðum til að leika á tölvur.","Garai hartako ordenagailu bidezko musikak ordenagailua jotzeko modu berriak bilatzera bultzatu zituen."],
    C04:["En lugar de copiar instrumentos existentes, ixi exploró los gráficos, el movimiento y el sonido como instrumentos.","Í stað þess að líkja eftir eldri hljóðfærum kannaði ixi myndrænt viðmót, hreyfingu og hljóð.","Lehendik zeuden tresnak kopiatu beharrean, ixi-k irudiak, mugimendua eta soinua esploratu zituen musika-tresna gisa."],
    C05:["A partir de 2001 aparecieron herramientas experimentales como Lauki, SpinDrum y Slicer.","Frá 2001 komu fram tilraunatæki á borð við Lauki, SpinDrum og Slicer.","2001etik aurrera Lauki, SpinDrum eta Slicer bezalako tresna esperimentalak agertu ziren."],
    C06:["Impartimos muchos talleres en universidades e instituciones artísticas, vinculando el desarrollo de software con la práctica artística mediante instalaciones y conciertos.","Við héldum fjölmörg námskeið í háskólum og listastofnunum og tengdum hugbúnaðarþróun við listræna iðkun með innsetningum og tónleikum.","Tailer ugari eman genituen unibertsitate eta arte-erakundeetan, softwarearen garapena eta praktika artistikoa instalazio eta kontzertuen bidez uztartuz."],
    C07:["ixiQuarks reunió instrumentos, síntesis y efectos en SuperCollider.","ixiQuarks sameinaði hljóðfæri, hljóðgervingu og hljóðbrellur í SuperCollider.","ixiQuarks-ek tresnak, sintesia eta efektuak elkartu zituen SuperCollider-en."],
    C08:["ixi lang exploró el live coding: escribir y modificar procesos musicales en plena actuación.","ixi lang kannaði lifandi kóðun: að skrifa og breyta tónlistarferlum meðan á flutningi stendur.","ixi lang-ek live coding-a esploratu zuen: musika-prozesuak emanaldian bertan idaztea eta aldatzea."],
    C09:["En el Backyard compartimos bibliotecas y herramientas propias de OSC para Python, Pure Data y SuperCollider, que ayudaron a muchas personas a crear experimentos sonoros y visuales. El netlabel publicó música.","Í Backyard deildum við okkar eigin OSC söfnum og verkfærum fyrir Python, Pure Data og SuperCollider sem hjálpuðu mörgum að skapa hljóðrænar og sjónrænar tilraunir. Netútgáfan gaf út tónlist.","Backyard-en Python, Pure Data eta SuperCollider-erako gure OSC liburutegiak eta tresnak partekatu genituen; jende askori soinu- eta ikusizko esperimentuak sortzen lagundu zioten. Sareko zigiluak musika argitaratu zuen."],
    C10:["Enrike continuó investigando la txalaparta vasca mediante la música generativa y el software.","Enrike hélt áfram að rannsaka basknesku txalaparta með skapandi tónlistarkerfum og hugbúnaði.","Enrikek euskal txalaparta ikertzen jarraitu zuen musika generatiboaren eta softwarearen bidez."],
    C11:["Su trabajo incluye música experimental, arte sonoro, docencia y colaboraciones, entre ellas con Ibon RG.","Verk hans ná til tilraunatónlistar, hljóðlistar, kennslu og samstarfs, meðal annars við Ibon RG.","Musika esperimentala, soinu-artea, irakaskuntza eta elkarlanak uztartzen ditu, besteak beste Ibon RG-rekin."],
    C12:["Thor desarrolló sistemas de live coding como Threnoscope y publicó Sonic Writing en 2019.","Thor þróaði lifandi kóðunarkerfi á borð við Threnoscope og gaf út Sonic Writing árið 2019.","Thor-ek Threnoscope bezalako live coding sistemak garatu eta Sonic Writing argitaratu zuen 2019an."],
    C13:["Su investigación en Sussex y la Universidad de Islandia explora también la IA creativa y los instrumentos inteligentes.","Rannsóknir hans við Sussex og Háskóla Íslands kanna einnig skapandi gervigreind og greind hljóðfæri.","Sussexeko eta Islandiako unibertsitateetan egiten duen ikerketak IA sortzailea eta musika-tresna adimendunak ere aztertzen ditu."],
    C14:["En 2026 comenzaron a regresar las aplicaciones más antiguas en versiones nuevas y ampliadas.","Árið 2026 fóru elstu forritin að snúa aftur í nýjum og endurbættum útgáfum.","2026an aplikazio zaharrenak bertsio berri eta zabalduetan itzultzen hasi ziren."],
    C15:["Los instrumentos renovados están disponibles para Windows, macOS y Linux como aplicaciones autónomas y plugins VST3, LV2 o AU.","Endurnýjuðu hljóðfærin eru fáanleg fyrir Windows, macOS og Linux sem sjálfstæð forrit og VST3, LV2 eða AU viðbætur.","Tresna berrituak Windows, macOS eta Linuxerako daude eskuragarri, aplikazio autonomo eta VST3, LV2 edo AU plugin gisa."],
    C16:["Slicer, Lauki, SpinDrum, StockSynth y GrainBox cuentan con nuevas versiones experimentales.","Slicer, Lauki, SpinDrum, StockSynth og GrainBox eru fáanleg í nýjum tilraunaútgáfum.","Slicer, Lauki, SpinDrum, StockSynth eta GrainBox-en bertsio esperimental berriak eskuragarri daude."],
    C17:["Las versiones web clásicas preservan interfaces e ideas anteriores para la investigación y la experimentación.","Klassísku vefútgáfurnar varðveita fyrri viðmót og hugmyndir til rannsókna og tilrauna.","Web bertsio klasikoek lehengo interfazeak eta ideiak gordetzen dituzte ikerketarako eta esperimentaziorako."],
    C18:["ixi lang y otros experimentos musicales se pueden explorar ahora directamente en un navegador moderno.","Nú má kanna ixi lang og aðrar tónlistartilraunir beint í nútímavafra.","ixi lang eta beste musika-esperimentu batzuk zuzenean esplora daitezke orain arakatzaile moderno batean."],
    C19:["El archivo conserva su identidad visual y sus materiales históricos, incluidas las referencias antiguas.","Safnið varðveitir upprunalegt útlit sitt og sögulegt efni, þar á meðal eldri tilvísanir.","Artxiboak jatorrizko nortasun bisuala eta material historikoak gordetzen ditu, erreferentzia zaharrak barne."],
    C20:["Veinticinco años después de las primeras herramientas, sigue la pregunta: ¿qué más puede ser un instrumento musical?","Tuttugu og fimm árum eftir fyrstu verkfærin stendur spurningin enn: hvað annað getur hljóðfæri verið?","Lehen tresnetatik hogeita bost urtera, galderak bizirik dirau: zer gehiago izan daiteke musika-tresna bat?"],
    C21:["Explora el software y su historia en www.ixi-audio.net.","Kannaðu hugbúnaðinn og sögu hans á www.ixi-audio.net.","Arakatu softwarea eta haren historia www.ixi-audio.net helbidean."],
}

class IxiHistoryRecorder(WebRecorder):
    app_name='ixi-history';version='2000–2026';url='https://www.ixi-audio.net/'
    size=(1024,600);baked_language='en'
    windowed_capture=True
    closing_url_margin=HISTORY_URL_MARGIN
    audio_options={'target_lufs':-23.0,'maximum_true_peak':-6.0}
    title='ixi audio — 25 years of experimental musical instruments (2001–2026)'
    description=('A short history of ixi audio, founded in London in 2000 by Enrike Hurtado and Thor Magnusson. '+BAUSOLA_DESCRIPTION+' From early graphic instruments and the many workshops at universities and art institutions, OSC libraries and tools for Python, Pure Data and SuperCollider, to ixiQuarks, ixi lang, independent artistic research and the 2026 software revival. Recorded from the actual website and its archives. Historical reconstructions and current applications remain experimental. Plug-in formats vary by platform (AU is macOS-only).\n\n'
                 'https://www.ixi-audio.net/\nhttps://nime.org/proc/nime2005_magnusson/\nhttps://www.druh.co.uk/current.html\nhttps://www.ixi-audio.net/content/archive/2001_2004.html\nhttps://www.buchsenhausen.at/en/fellow/ixi-software-enrike-hurtado-und-thor-magnusson/\nhttps://www.ixi-audio.net/txalaparta/digital/index_es.html\nhttps://thormagnusson.github.io/threnoscope/\nhttps://users.sussex.ac.uk/~thm21/\nhttps://www.sonicwriting.org/blog/sonicwriting\nhttps://www.bloomsbury.com/uk/sonic-writing-9781501313868/\nhttps://www.ixi-audio.net/content/download/ixiquarks/videos.html\nhttps://iil.is/\nhttps://enrike.ixi-audio.net/\n')
    translations=TRANSLATIONS;thumbnail_caption=C16

    def __init__(self,url,folder,soundtrack=None):
        super().__init__(url,folder)
        self.soundtrack=Path(soundtrack).resolve() if soundtrack is not None else None

    @property
    def silence_website_audio(self):
        return self.soundtrack is None

    def prepare_page(self):
        self.site_layout,_=site_content(self.page)
        write_history_policy(self.diagnostic,self.soundtrack)

    def navigate(self,path,body=None):
        if body:
            self.site_layout=navigate_body(self.page,self.url,path,body,self.site_layout)
        else:
            goto(self.page,urljoin(self.url,path))
            if not path or path.startswith('content/'):
                self.site_layout,_=site_content(self.page)
        self.check_windowed_capture()
        self.hold(1.3)

    def archive(self,period):
        self.navigate('content/news.html',f'content/archive/{period}.html')

    def body(self,path):
        self.navigate('content/software.html',path)

    def scroll(self,amount,ixi_content=True):
        scroll_content(self.page,amount,ixi_content)
        self.hold(1.2)

    def highlight(self,phrase,ixi_content=True):
        highlight_content(self.page,phrase,ixi_content)
        self.hold(1)

    def remember_closing_view(self,name):
        self.check_windowed_capture()
        remember_view(self.page,self.diagnostic/f'history-close-{name}.png')

    def show_closing_view(self,name):
        show_remembered_view(self.page,self.diagnostic/f'history-close-{name}.png')
        self.check_windowed_capture()
        self.hold(1.3)

    def perform(self):
        self.begin('02-origins',C02);self.navigate('content/about.html');self.hold(9);self.end_scene()
        self.begin('02b-bausola',C02B);self.archive('2001_2004');self.highlight('Huddersfield rocks!');self.hold(19);self.end_scene()
        self.begin('03-laptop',C03);self.navigate('content/about.html');self.scroll(220);self.hold(9);self.end_scene()
        self.begin('04-interface',C04);self.navigate('content/software.html');self.hold(10);self.end_scene()
        self.begin('05-first-instruments',C05);self.body('content/body_software_lauki.html');self.highlight('Earlier version');self.hold(5);self.body('content/body_software_spindrum.html');self.highlight('Earlier version');self.hold(5);self.body('content/body_software_slicer.html');self.highlight('Earlier version');self.hold(5);self.end_scene()
        self.begin('06-workshops',C06);self.archive('2001_2004');self.hold(5);self.scroll(350);self.hold(6);self.end_scene()
        self.begin('07-quarks',C07);self.body('content/body_software_ixiquarks.html');self.hold(8);self.scroll(240);self.hold(5);self.end_scene()
        self.begin('08-live-coding',C08);self.body('content/body_software_ixilang.html');self.hold(8);self.archive('2009_2012');self.highlight('ixi lang workshop');self.hold(6);self.end_scene()
        self.begin('09-backyard-label',C09);self.navigate('content/backyard.html');self.hold(7);self.navigate('content/label.html');self.hold(7);self.end_scene()
        self.begin('10-enrike-txalaparta',C10);self.navigate('txalaparta/digital/index_es.html');self.hold(10);self.scroll(350,False);self.hold(6);self.end_scene()
        self.begin('11-enrike-practice',C11);self.navigate('content/news.html','content/body_news.html');self.highlight('Ibon RG & Enrike Hurtado');self.hold(6);self.navigate('https://enrike.ixi-audio.net/');self.hold(7);self.end_scene()
        self.begin('12-thor-live-coding',C12);self.archive('2013_2016');self.highlight('Threnoscope & voice');self.hold(7);self.navigate('content/news.html','content/body_news.html');self.highlight('The Book is Out!');self.hold(7);self.end_scene()
        self.begin('13-thor-research',C13);self.navigate('https://iil.is/about');self.hold(12);self.end_scene()
        self.begin('14-return',C14);self.navigate('');self.hold(13);self.remember_closing_view('home');self.end_scene()
        self.begin('15-five-instruments',C16);self.navigate('content/software.html');self.hold(22);self.remember_closing_view('software');self.end_scene()
        self.begin('16-classic-archive',C17);self.navigate('classic-web-port/');self.hold(6);self.scroll(400,False);self.hold(7);self.end_scene()
        self.begin('17-web-ports',C18);self.body('content/body_software_ixilang.html');self.hold(7);self.scroll(250);self.hold(6);self.end_scene()
        self.begin('18-preservation',C19);self.archive('2005_2008');self.hold(7);self.scroll(300);self.hold(6);self.end_scene()
        self.begin('19-continuity',C20);self.navigate('content/about.html');self.hold(8);self.end_scene()
        self.begin('20-platforms',C15);self.show_closing_view('software');self.hold(7);self.end_scene()
        self.begin('21-link',C21);self.show_closing_view('home');self.hold(8);self.end_scene();self.cues[-1][1]=self.elapsed()

    def attach_soundtrack(self):
        from engine.history_soundtrack import attach_history_soundtrack
        candidate=self.folder/'capture-with-soundtrack.mkv'
        attach_history_soundtrack(self.raw,self.soundtrack,candidate,self.diagnostic)
        candidate.replace(self.raw)
        self.description+='\nSoundtrack: '+self.soundtrack.name+' (local audio supplied for this documentary; not the audio of the website).\n'

    def edit_picture(self,candidate,events):
        # The fresh master has already been synthesized using speech_text.
        from engine.history_revision import mark_history_pronunciation
        mark_history_pronunciation(self.diagnostic)
        from engine.history_montage import (montage,demos_root,save_website_base,
            preserve_tracks,write_montage_tracks,retime_cues,LANGS)
        import subprocess
        edited=self.diagnostic/'montage-candidate.mp4'
        cues=[[e['start'],e['end'],cue[2]] for e,cue in zip(events,self.cues)]
        tracks=[self.folder/f'ixi-history-demo-{lang}.srt' for lang in LANGS]
        saved=None
        try:
            master=save_website_base(candidate,self.diagnostic)
            saved=preserve_tracks(tracks,self.diagnostic)
            report=self.diagnostic/'history-montage.json'
            from engine.history_dru import ensure_dru
            from engine.history_montage import CLASSIC_CACHE
            if len(cues)==22:ensure_dru(demos_root()/CLASSIC_CACHE)
            montage(master,edited,cues,demos_root(),report)
            removed=json.loads(report.read_text())['removed_pauses']
            write_montage_tracks(saved,self.folder,removed)
            delivery=retime_cues(self.cues,removed,strict=False)
            edited.replace(candidate)
            self.delivery_cues=delivery
        except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:
            edited.unlink(missing_ok=True)
            if saved:write_montage_tracks(saved,self.folder,[])
            (self.diagnostic/'history-montage.json').unlink(missing_ok=True)
            warning=f'History cutaways skipped; website-only recording retained: {err}'
            (self.diagnostic/'history-montage-warning.txt').write_text(warning+'\n')
            print(warning,flush=True)

    def finish(self):
        self.close_capture()
        if self.soundtrack is not None:self.attach_soundtrack()
        else:self.description+='\nAudio: English narration and the original sounds of the featured instruments; no background soundtrack.\n'
        super().finish()

def self_test(folder):
    assert IxiHistoryRecorder.size==(1024,600)
    assert IxiHistoryRecorder.baked_language=='en'
    assert len(TRANSLATIONS)==22
