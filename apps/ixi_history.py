"""Historical introduction to ixi audio: record the actual website, not a reconstruction."""
from __future__ import annotations
import json, math
from pathlib import Path
from urllib.parse import urljoin
from engine.captions import INTRO, media_duration
from engine.util import run, output
from engine.web import WebRecorder

C02="ixi audio began in London in 2000, founded by Enrike Hurtado and Thor Magnusson."
C03="The early laptop music scene inspired a search for new ways to play computers."
C04="Instead of copying existing instruments, ixi explored graphics, movement and sound as instruments."
C05="From 2001 onwards, experimental tools such as Lauki, SpinDrum and Slicer appeared."
C06="Workshops, installations and concerts connected software development with artistic practice."
C07="ixiQuarks brought instruments, synthesis and effects together in SuperCollider."
C08="ixi lang explored live coding: writing and changing musical processes while performing."
C09="The Backyard and the ixi netlabel extended the project to code, learning and music releases."
C10="Enrike went on to research the Basque txalaparta through generative music and software."
C11="His work includes experimental music, sound art, teaching and collaborations, including with Ibon RG."
C12="Thor developed live coding systems such as the Threnoscope and published Sonic Writing in 2019."
C13="His research at Sussex and the University of Iceland also explores creative AI and intelligent instruments."
C14="In 2026, the oldest applications began to return in new and expanded versions."
C15="Rebuilt in C++/JUCE for Windows, macOS and Linux: standalone and VST3, LV2 or AU plug-ins."
C16="Slicer, Lauki, SpinDrum, StockSynth and GrainBox are available in experimental new builds."
C17="Classic web ports preserve earlier interfaces and ideas for research and experimentation."
C18="ixi lang and FishTank can now be explored directly in a modern browser."
C19="The archive retains its original visual identity and historical material, including old references."
C20="Twenty-five years after the first tools, the question remains: what else can a musical instrument be?"
C21="Explore the software and its history at www.ixi-audio.net."

TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["ixi audio nació en Londres en 2000, fundado por Enrike Hurtado y Thor Magnusson.","ixi audio varð til í London árið 2000, stofnað af Enrike Hurtado og Thor Magnusson.","ixi audio Londresen sortu zuten 2000. urtean Enrike Hurtadok eta Thor Magnusson-ek."],
    C03:["La escena de música con portátiles de aquella época inspiró la búsqueda de nuevas formas de tocar el ordenador.","Tölvutónlistarsenan á þessum árum vakti leit að nýjum leiðum til að leika á tölvur.","Garai hartako ordenagailu bidezko musikak ordenagailua jotzeko modu berriak bilatzera bultzatu zituen."],
    C04:["En lugar de copiar instrumentos existentes, ixi exploró los gráficos, el movimiento y el sonido como instrumentos.","Í stað þess að líkja eftir eldri hljóðfærum kannaði ixi myndrænt viðmót, hreyfingu og hljóð.","Lehendik zeuden tresnak kopiatu beharrean, ixi-k irudiak, mugimendua eta soinua esploratu zituen musika-tresna gisa."],
    C05:["A partir de 2001 aparecieron herramientas experimentales como Lauki, SpinDrum y Slicer.","Frá 2001 komu fram tilraunatæki á borð við Lauki, SpinDrum og Slicer.","2001etik aurrera Lauki, SpinDrum eta Slicer bezalako tresna esperimentalak agertu ziren."],
    C06:["Talleres, instalaciones y conciertos conectaron el desarrollo de software con la práctica artística.","Vinnustofur, innsetningar og tónleikar tengdu hugbúnaðarþróun við listræna iðkun.","Tailerrek, instalazioek eta kontzertuek softwarearen garapena eta praktika artistikoa lotu zituzten."],
    C07:["ixiQuarks reunió instrumentos, síntesis y efectos en SuperCollider.","ixiQuarks sameinaði hljóðfæri, hljóðgervingu og hljóðbrellur í SuperCollider.","ixiQuarks-ek tresnak, sintesia eta efektuak elkartu zituen SuperCollider-en."],
    C08:["ixi lang exploró el live coding: escribir y modificar procesos musicales en plena actuación.","ixi lang kannaði lifandi kóðun: að skrifa og breyta tónlistarferlum meðan á flutningi stendur.","ixi lang-ek live coding-a esploratu zuen: musika-prozesuak emanaldian bertan idaztea eta aldatzea."],
    C09:["Backyard y el sello en línea de ixi ampliaron el proyecto al código, el aprendizaje y las ediciones musicales.","Backyard og netútgáfa ixi víkkuðu verkefnið út í kóða, nám og tónlistarútgáfu.","Backyard-ek eta ixi-ren sareko zigiluak kodea, ikaskuntza eta musika-argitalpenak jorratu zituzten."],
    C10:["Enrike continuó investigando la txalaparta vasca mediante la música generativa y el software.","Enrike hélt áfram að rannsaka basknesku txalaparta með skapandi tónlistarkerfum og hugbúnaði.","Enrikek euskal txalaparta ikertzen jarraitu zuen musika generatiboaren eta softwarearen bidez."],
    C11:["Su trabajo incluye música experimental, arte sonoro, docencia y colaboraciones, entre ellas con Ibon RG.","Verk hans ná til tilraunatónlistar, hljóðlistar, kennslu og samstarfs, meðal annars við Ibon RG.","Musika esperimentala, soinu-artea, irakaskuntza eta elkarlanak uztartzen ditu, besteak beste Ibon RG-rekin."],
    C12:["Thor desarrolló sistemas de live coding como Threnoscope y publicó Sonic Writing en 2019.","Thor þróaði lifandi kóðunarkerfi á borð við Threnoscope og gaf út Sonic Writing árið 2019.","Thor-ek Threnoscope bezalako live coding sistemak garatu eta Sonic Writing argitaratu zuen 2019an."],
    C13:["Su investigación en Sussex y la Universidad de Islandia explora también la IA creativa y los instrumentos inteligentes.","Rannsóknir hans við Sussex og Háskóla Íslands kanna einnig skapandi gervigreind og greind hljóðfæri.","Sussexeko eta Islandiako unibertsitateetan egiten duen ikerketak IA sortzailea eta musika-tresna adimendunak ere aztertzen ditu."],
    C14:["En 2026 comenzaron a regresar las aplicaciones más antiguas en versiones nuevas y ampliadas.","Árið 2026 fóru elstu forritin að snúa aftur í nýjum og endurbættum útgáfum.","2026an aplikazio zaharrenak bertsio berri eta zabalduetan itzultzen hasi ziren."],
    C15:["Reconstruidos en C++/JUCE para Windows, macOS y Linux: autónomos y plugins VST3, LV2 o AU.","Endurbyggð í C++/JUCE fyrir Windows, macOS og Linux: sjálfstæð forrit og VST3, LV2 eða AU viðbætur.","C++/JUCE bidez berreraikiak Windows, macOS eta Linuxerako: autonomoak eta VST3, LV2 edo AU pluginak."],
    C16:["Slicer, Lauki, SpinDrum, StockSynth y GrainBox cuentan con nuevas versiones experimentales.","Slicer, Lauki, SpinDrum, StockSynth og GrainBox eru fáanleg í nýjum tilraunaútgáfum.","Slicer, Lauki, SpinDrum, StockSynth eta GrainBox-en bertsio esperimental berriak eskuragarri daude."],
    C17:["Las versiones web clásicas preservan interfaces e ideas anteriores para la investigación y la experimentación.","Klassísku vefútgáfurnar varðveita fyrri viðmót og hugmyndir til rannsókna og tilrauna.","Web bertsio klasikoek lehengo interfazeak eta ideiak gordetzen dituzte ikerketarako eta esperimentaziorako."],
    C18:["ixi lang y FishTank se pueden explorar ahora directamente en un navegador moderno.","Nú má kanna ixi lang og FishTank beint í nútímavafra.","ixi lang eta FishTank orain zuzenean esplora daitezke arakatzaile moderno batean."],
    C19:["El archivo conserva su identidad visual y sus materiales históricos, incluidas las referencias antiguas.","Safnið varðveitir upprunalegt útlit sitt og sögulegt efni, þar á meðal eldri tilvísanir.","Artxiboak jatorrizko nortasun bisuala eta material historikoak gordetzen ditu, erreferentzia zaharrak barne."],
    C20:["Veinticinco años después de las primeras herramientas, sigue la pregunta: ¿qué más puede ser un instrumento musical?","Tuttugu og fimm árum eftir fyrstu verkfærin stendur spurningin enn: hvað annað getur hljóðfæri verið?","Lehen tresnetatik hogeita bost urtera, galderak bizirik dirau: zer gehiago izan daiteke musika-tresna bat?"],
    C21:["Explora el software y su historia en www.ixi-audio.net.","Kannaðu hugbúnaðinn og sögu hans á www.ixi-audio.net.","Arakatu softwarea eta haren historia www.ixi-audio.net helbidean."],
}

class IxiHistoryRecorder(WebRecorder):
    app_name='ixi-history';version='2000–2026';url='https://www.ixi-audio.net/'
    size=(1024,600);baked_language='en'
    audio_options={'target_lufs':-23.0,'maximum_true_peak':-6.0}
    title='ixi audio — 25 years of experimental musical instruments (2001–2026)'
    description=('A short history of ixi audio, founded in London in 2000 by Enrike Hurtado and Thor Magnusson. From early graphic instruments and the international workshops to ixiQuarks, ixi lang, independent artistic research and the 2026 software revival. Recorded from the actual website and its archives. Historical reconstructions and current applications remain experimental. Plug-in formats vary by platform (AU is macOS-only).\n\n'
                 'https://www.ixi-audio.net/\nhttps://nime.org/proc/nime2005_magnusson/\nhttps://www.buchsenhausen.at/en/fellow/ixi-software-enrike-hurtado-und-thor-magnusson/\nhttps://www.ixi-audio.net/txalaparta/digital/index_es.html\nhttps://thormagnusson.github.io/threnoscope/\nhttps://iil.is/\nhttps://enrike.ixi-audio.net/\n')
    translations=TRANSLATIONS;thumbnail_caption=C16

    def __init__(self,url,folder,soundtrack):
        super().__init__(url,folder)
        self.soundtrack=Path(soundtrack).resolve()

    def prepare_page(self):
        self.body_frame()

    def body_frame(self):
        self.page.locator('frame[name="body"]').wait_for(state='attached',timeout=20000)
        frame=self.page.frame(name='body')
        if frame is None:raise RuntimeError('The original ixi website body frame was not found.')
        frame.locator('body').wait_for(state='attached')
        return frame

    def navigate(self,path,body=None):
        target=urljoin(self.url,path)
        response=self.page.goto(target,wait_until='domcontentloaded',timeout=45000)
        if response is not None and not response.ok:raise RuntimeError('Cannot load '+target)
        if body:
            target=urljoin(self.url,body)
            response=self.body_frame().goto(target,wait_until='domcontentloaded',timeout=45000)
            if response is not None and not response.ok:raise RuntimeError('Cannot load '+target)
        self.hold(1.3)

    def archive(self,period):
        self.navigate('',f'content/archive/{period}.html')

    def body(self,path):
        self.navigate('content/software.html',path)

    def scroll(self,amount,framed=True):
        target=self.body_frame() if framed else self.page
        target.evaluate("(n)=>window.scrollBy({top:n,behavior:'smooth'})",amount)
        self.hold(1.2)

    def highlight(self,phrase,framed=True):
        target=self.body_frame() if framed else self.page
        locator=target.get_by_text(phrase,exact=False).first
        if locator.count():
            locator.scroll_into_view_if_needed(timeout=5000)
        self.hold(1)

    def perform(self):
        self.begin('02-origins',C02);self.navigate('content/about.html');self.hold(9);self.end_scene()
        self.begin('03-laptop',C03);self.scroll(220);self.hold(9);self.end_scene()
        self.begin('04-interface',C04);self.navigate('content/software.html');self.hold(10);self.end_scene()
        self.begin('05-first-instruments',C05);self.body('content/body_software_lauki.html');self.highlight('Earlier version');self.hold(5);self.body('content/body_software_spindrum.html');self.highlight('Earlier version');self.hold(5);self.body('content/body_software_slicer.html');self.highlight('Earlier version');self.hold(5);self.end_scene()
        self.begin('06-workshops',C06);self.archive('2001_2004');self.hold(5);self.scroll(350);self.hold(6);self.end_scene()
        self.begin('07-quarks',C07);self.body('content/body_software_ixiquarks.html');self.hold(8);self.scroll(240);self.hold(5);self.end_scene()
        self.begin('08-live-coding',C08);self.archive('2009_2012');self.highlight('ixi lang workshop');self.hold(6);self.body('content/body_software_ixilang.html');self.hold(8);self.end_scene()
        self.begin('09-backyard-label',C09);self.navigate('content/backyard.html');self.hold(7);self.navigate('content/label.html');self.hold(7);self.end_scene()
        self.begin('10-enrike-txalaparta',C10);self.navigate('txalaparta/digital/index_es.html');self.hold(10);self.scroll(350,False);self.hold(6);self.end_scene()
        self.begin('11-enrike-practice',C11);self.navigate('');self.highlight('Ibon RG & Enrike Hurtado');self.hold(6);self.navigate('https://enrike.ixi-audio.net/');self.hold(7);self.end_scene()
        self.begin('12-thor-live-coding',C12);self.archive('2013_2016');self.highlight('Threnoscope & voice');self.hold(7);self.navigate('');self.highlight('The Book is Out!');self.hold(7);self.end_scene()
        self.begin('13-thor-research',C13);self.navigate('https://iil.is/about');self.hold(12);self.end_scene()
        self.begin('14-return',C14);self.navigate('');self.hold(10);self.end_scene()
        self.begin('15-platforms',C15);self.body('content/body_software.html');self.hold(11);self.end_scene()
        self.begin('16-five-instruments',C16);self.navigate('content/software.html');self.hold(12);self.end_scene()
        self.begin('17-classic-archive',C17);self.navigate('classic-web-port/');self.hold(6);self.scroll(400,False);self.hold(7);self.end_scene()
        self.begin('18-web-ports',C18);self.body('content/body_software_ixilang.html');self.hold(6);self.navigate('https://enrike.ixi-audio.net/FishTank/');self.hold(7);self.end_scene()
        self.begin('19-preservation',C19);self.archive('2005_2008');self.hold(7);self.scroll(300);self.hold(6);self.end_scene()
        self.begin('20-continuity',C20);self.navigate('content/about.html');self.hold(12);self.end_scene()
        self.begin('21-link',C21);self.navigate('');self.hold(8);self.end_scene();self.cues[-1][1]=self.elapsed()

    def attach_soundtrack(self):
        # The website is silent; this is explicitly a previously recorded
        # soundtrack, not audio generated by the pages shown.
        length=media_duration(self.raw)
        source_length=media_duration(self.soundtrack)
        if source_length<10:raise RuntimeError('Choose a soundtrack of at least 10 seconds.')
        trim=15 if self.soundtrack.stem.endswith('-demo-hybrid') and source_length>40 else 0
        end=source_length-2 if trim else source_length
        segment=self.work/'soundtrack-segment.wav'
        run('ffmpeg','-hide_banner','-y','-loglevel','error','-ss',str(trim),'-i',self.soundtrack,
            '-t',str(end-trim),'-map','0:a:0','-vn','-af','volume=-3dB','-ac','2','-ar','48000','-c:a','pcm_s16le',segment)
        seglen=media_duration(segment)
        overlap=1.5
        count=max(1,math.ceil((length+25-overlap)/(seglen-overlap)))
        looped=segment
        if count>1:
            looped=self.work/'soundtrack-loop.wav'
            chain=[];last='0:a'
            for i in range(1,count):
                name=f'x{i}'
                chain.append(f'[{last}][{i}:a]acrossfade=d={overlap}:c1=tri:c2=tri[{name}]')
                last=name
            inputs=[arg for _ in range(count) for arg in ('-i',segment)]
            run('ffmpeg','-hide_banner','-y','-loglevel','error',*inputs,'-filter_complex',';'.join(chain),
                '-map',f'[{last}]','-c:a','pcm_s16le',looped)
        if media_duration(looped)<length:
            raise RuntimeError('Soundtrack is shorter than the web recording after crossfading.')
        # Sparse music may have gaps. Choose an offset whose final few seconds
        # actually contain resonance, rather than ending on an accidental silence.
        offset=0
        if self.soundtrack.name=='FishTank-ambient.wav':
            import re, subprocess as sp
            max_offset=min(24,int(media_duration(looped)-length))
            for shift in range(0,max_offset+1,2):
                result=sp.run(['ffmpeg','-hide_banner','-ss',str(max(0,length+shift-8)),
                    '-i',str(looped),'-t','6','-af','volumedetect','-f','null','-'],
                     capture_output=True,text=True,check=True)
                mean=re.search(r'mean_volume:\\s*(-?[\\d.]+) dB',result.stderr)
                if mean and float(mean[1])>-52:
                    offset=shift;break
        candidate=self.folder/'capture-with-soundtrack.mkv'
        run('ffmpeg','-hide_banner','-y','-loglevel','error','-i',self.raw,'-ss',str(offset),'-i',looped,
            '-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','pcm_s16le','-shortest',candidate)
        if media_duration(candidate)<length-.5:
            raise RuntimeError('Soundtrack mux unexpectedly shortened the web recording.')
        self.raw.unlink();candidate.replace(self.raw)
        self.description+='\nSoundtrack: '+self.soundtrack.name+' (local audio supplied for this documentary; not the audio of the website).\n'
        (self.diagnostic/'soundtrack.json').write_text(json.dumps({'file':str(self.soundtrack),'source_duration':source_length,'trim_start':trim,'crossfade_seconds':overlap,'repetitions':count,'offset_seconds':offset},indent=2))

    def finish(self):
        self.close_capture()
        self.attach_soundtrack()
        super().finish()

def self_test(folder):
    assert IxiHistoryRecorder.size==(1024,600)
    assert IxiHistoryRecorder.baked_language=='en'
    assert len(TRANSLATIONS)==21
