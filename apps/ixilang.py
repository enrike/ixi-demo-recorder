"""ixi lang web: real keystrokes, original scores and the site's own Web Audio."""
import json
from engine.captions import INTRO
from engine.web import WebRecorder

URL = "https://www.ixi-audio.net/ixilang/ixi-lang-web.html"
C_END = "www.ixi-audio.net/ixilang/ixi-lang-web.html"
C01 = "ixi lang — a live coding language for musical performance by Thor Magnusson / ixi audio."
C02 = "Letters trigger samples. Spaces and dots leave time between sounds."
C03 = "Independent agents repeat scores of unequal lengths, creating shifting rhythms."
C04 = "Numbers describe melodic pitches in the current scale."
C05 = "A concrete score controls the amplitude of a looping sample."
C06 = "Change a score while it plays: shift, reverse or shuffle its events."
C07 = "Small changes in timing, pitch and stereo position reshape the texture."
C08 = "Add reverb and delay without interrupting the other agents."
C09 = "Doze and perk put agents to sleep and wake them up."
C10 = "Schedule future transformations and let the code keep performing."
C11 = "Listen to the pattern continually reorganising itself."
C12 = "Play ixi lang online in your browser. No installation required."
TRANSLATIONS = {
    INTRO: ("ixi audio es un proyecto de software musical experimental e investigación artística.",
            "ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.",
            "ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."),
    C01: ("ixi lang — un lenguaje de live coding para la interpretación musical de Thor Magnusson / ixi audio.",
          "ixi lang — forritunarmál fyrir lifandi tónlistarflutning eftir Thor Magnusson / ixi audio.",
          "ixi lang — Thor Magnusson / ixi audio-ren zuzeneko musika-koderako lengoaia."),
    C02: ("Las letras disparan muestras. Los espacios y puntos dejan tiempo entre sonidos.",
          "Stafir kveikja á hljóðsýnum. Bil og punktar skilja eftir tíma milli hljóða.",
          "Letrek laginak abiarazten dituzte. Zuriuneek eta puntuek tartea uzten dute soinuen artean."),
    C03: ("Agentes independientes repiten partituras de distinta duración y crean ritmos cambiantes.",
          "Óháðir gerendur endurtaka mislangar nótnaraðir og skapa breytilegan takt.",
          "Agente independenteek iraupen desberdineko partiturak errepikatu eta erritmo aldakorrak sortzen dituzte."),
    C04: ("Los números indican las alturas melódicas en la escala activa.",
          "Tölurnar tákna tónhæðir laglínunnar í virka tónstiganum.",
          "Zenbakiek unean uneko eskalako tonu melodikoak adierazten dituzte."),
    C05: ("Una partitura concreta controla la amplitud de una muestra en bucle.",
          "Steinsteypt nótnaröð stýrir hljóðstyrk hljóðsýnis sem endurtekur sig.",
          "Partitura konkretu batek begiztan dagoen laginaren anplitudea kontrolatzen du."),
    C06: ("Transforma una partitura mientras suena: desplaza, invierte o mezcla sus eventos.",
          "Breyttu röðinni meðan hún hljómar: hliðraðu, snúðu við eða stokkaðu atburðina.",
          "Eraldatu partitura jotzen ari den bitartean: desplazatu, irauli edo nahastu gertaerak."),
    C07: ("Pequeños cambios de tiempo, afinación y posición estéreo transforman la textura.",
          "Smávægilegar breytingar á tíma, tónhæð og staðsetningu í víðómi móta áferðina.",
          "Denboraren, tonuaren eta estereo-kokapenaren aldaketa txikiek testura eraldatzen dute."),
    C08: ("Añade reverberación y delay sin interrumpir los demás agentes.",
          "Bættu við endurómun og seinkun án þess að trufla hina gerendurna.",
          "Gehitu erreberberazioa eta atzerapena gainerako agenteak eten gabe."),
    C09: ("Doze y perk permiten dormir y despertar a los agentes.",
          "Doze og perk svæfa gerendurna og vekja þá aftur.",
          "Doze eta perk komandoek agenteak loarazi eta berriz esnatzen dituzte."),
    C10: ("Programa transformaciones futuras y deja que el código siga interpretando.",
          "Tímasettu breytingar fram í tímann og leyfðu kóðanum að halda áfram að spila.",
          "Programatu geroko eraldaketak eta utzi kodeari jotzen jarraitzen."),
    C11: ("Escucha cómo el patrón se reorganiza continuamente.",
          "Hlustaðu á mynstrið endurskipuleggja sig stöðugt.",
          "Entzun patroia etengabe berrantolatzen den bitartean."),
    C12: ("Usa ixi lang en línea desde el navegador. No requiere instalación.",
          "Notaðu ixi lang á netinu í vafranum. Engrar uppsetningar er þörf.",
          "Erabili ixi lang sarean, arakatzailean. Ez du instalaziorik behar."),
    C_END: (C_END,C_END,C_END),
}

# The spaces between characters are part of the original composition.
# These deliberately short lines remain legible in a true portrait crop.
TEMPO = "tempo 88"
SCALE = "scale minor"
DUST = "dust -> |b    x    |<28>"
IRON = "iron -> | d    s      |<82>"
WOOD = "wood -> wood[1   5   3  ]*2"
AIR = "air -> snow{0 3 1 4 0}*3"
SHIFT = ">shift iron 3"
REVERSE = "reverse wood"
SHAKE = "shake dust"
STRETCH = "* iron 1.5"
PITCH = "- wood 5"
PAN = "< wood 2486"
REVERB = "wood >> reverbL"
DELAY = "iron >> delay"
DOZE = "doze iron"
PERK = "perk iron"
FUTURE = "future 2:6 >> >shift iron 2"
FUTURE_SHORT = "future 1.5:6 >> >shift iron 2"
COMMANDS = (TEMPO,SCALE,DUST,IRON,WOOD,AIR,SHIFT,REVERSE,SHAKE,STRETCH,
            PITCH,PAN,REVERB,DELAY,DOZE,PERK,FUTURE,FUTURE_SHORT)


class IxiLangRecorder(WebRecorder):
    app_name="ixi lang"
    version="web 0.1"
    url=URL
    translations=TRANSLATIONS
    title="ixi lang — Live coding and shifting musical patterns | ixi audio"
    description=("ixi lang is a live coding language for musical performance by Thor Magnusson / ixi audio. "
                 "Independent rhythmic, melodic and concrete scores transform in real time through written commands, "
                 "effects and scheduled operations. Listen to the actual browser instrument.\n\nPlay online: "+URL)
    thumbnail_caption=C10

    def prepare_page(self):
        self.editor=self.page.locator("#editor")
        self.editor.wait_for(state="visible")
        self.tap("#start")
        self.page.wait_for_function("() => window.ixi?.audio?.ctx?.state === 'running'",timeout=25000)
        if self.page.evaluate("() => !['bellrip3','snork','rotatingIron','spark','snow'].every(n => ixi.audio.buffers[n])"):
            raise RuntimeError("The original ixi lang sample bank did not load.")
        # Replace the starter tutorial in the actual textarea, not the page UI.
        # Leave some space above the scores for the social title overlay.
        self.editor.fill("// ixi lang\n// spaces are time\n\n")
        self.commands=[]
        self.code(TEMPO,SCALE,DUST)
        self.verify_agent("dust","rhythm")
        self.verify_audio_route()
        self.hold(1.0)

    def code(self,*lines):
        for line in lines:
            before=self.page.evaluate("() => [ixi.engine.history.length, ixi.engine.errors.length]")
            self.editor.focus()
            self.editor.press("Control+End")
            if not self.editor.input_value().endswith("\n"):self.editor.press("Enter")
            # Real keyboard input and the original evaluation shortcut.
            self.page.keyboard.type(line,delay=32)
            self.editor.press("Control+Enter")
            self.page.wait_for_function(
                "([h,e]) => ixi.engine.history.length>h || ixi.engine.errors.length>e",arg=before)
            result=self.page.evaluate("() => ({last:ixi.engine.history.at(-1)?.line,errors:ixi.engine.errors})")
            if result["errors"] or result["last"]!=line:
                raise RuntimeError("ixi lang rejected or did not evaluate "+repr(line)+": "+repr(result))
            self.commands.append(line)
            self.hold(.40)

    def verify_agent(self,name,mode=None,state="playing"):
        result=self.page.evaluate("""id => { const a=ixi.engine.agents.get(id);
              return a ? {mode:a.mode,state:a.state,cycle:a.pattern.cycle,fx:a.fx} : null; }""",name)
        if not result or (mode and result["mode"]!=mode) or result["state"]!=state:
            raise RuntimeError("Unexpected ixi lang agent state: "+name+" "+repr(result))
        return result

    def start_future(self,command):
        self.before_future=self.page.evaluate("() => ixi.engine.agents.get('iron').score")
        self.code(command)
        self.page.wait_for_function("() => ixi.engine.tasks.some(t => t.name === 'iron')")

    def proof(self):
        # The scheduled command must have actually rewritten the agent,
        # not merely appeared in the editor or entered the task queue.
        self.page.wait_for_function(
            "before => ixi.engine.agents.get('iron').score !== before",arg=self.before_future)
        data=self.page.evaluate("""() => ({state:ixi.engine.state(), errors:ixi.engine.errors,
           tasks:ixi.engine.tasks.map(t=>({name:t.name,count:t.count})),
           audio:ixi.audio.ctx.state,
           cycles:[...ixi.engine.agents.values()].map(a=>[a.id,a.pattern.cycle])})""")
        (self.diagnostic/"live-performance.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
        (self.diagnostic/"performed-code.txt").write_text("\n".join(self.commands)+"\n",encoding="utf-8")
        if data["errors"] or data["audio"]!="running":raise RuntimeError("ixi lang performance reported errors")
        if len([a for a in data["state"]["agents"] if a["state"]=="playing"])<3:
            raise RuntimeError("Expected at least three sounding agents at the outro.")
        self.verify_agent("wood","melody")
        if "reverbL" not in self.verify_agent("wood")["fx"]:raise RuntimeError("Expected native reverb effect.")

    def perform(self):
        self.begin("02-language",C01);self.hold(5);self.end_scene()
        self.begin("03-samples",C02);self.hold(7);self.end_scene()
        self.begin("04-cycles",C03);self.code(IRON);self.verify_agent("iron","rhythm");self.hold(8);self.end_scene()
        self.begin("05-melody",C04);self.code(WOOD);self.verify_agent("wood","melody");self.hold(8);self.end_scene()
        self.begin("06-concrete",C05);self.code(AIR);self.verify_agent("air","concrete");self.hold(9);self.end_scene()
        self.begin("07-rewrite",C06);self.code(SHIFT);self.hold(3);self.code(REVERSE,SHAKE);self.hold(6);self.end_scene()
        self.begin("08-space",C07);self.code(STRETCH,PITCH,PAN);self.hold(7);self.end_scene()
        self.begin("09-effects",C08);self.code(REVERB,DELAY);self.hold(9);self.end_scene()
        self.begin("10-sleep",C09);self.code(DOZE);self.verify_agent("iron",state="sleeping");self.hold(5);self.code(PERK);self.verify_agent("iron");self.hold(5);self.end_scene()
        self.begin("11-future",C10);self.start_future(FUTURE);self.hold(12.5);self.end_scene()
        self.begin("12-listen",C11);self.hold(12);self.proof();self.end_scene()
        self.begin("13-online",C12);self.hold(6);self.end_scene()
        self.begin("14-link",C_END);self.hold(5);self.end_scene()


def self_test(folder):
    assert len(set(COMMANDS))==len(COMMANDS)
    assert all(len(s)<=30 and "\n" not in s for s in COMMANDS)
    # Unequal rhythmic cycles with rests; no regular grid of constant hits.
    dust=DUST.split("|")[1];iron=IRON.split("|")[1]
    assert len(dust)!=len(iron) and sum(c!=" " for c in dust)==sum(c!=" " for c in iron)==2
    assert WOOD.count("[")==1 and AIR.count("{")==1
    assert C_END==URL.split("://")[1]
    (folder/"example-score.txt").write_text("\n".join(COMMANDS),encoding="utf-8")
