"""Short, instrument-specific performances for portrait social videos."""
import json
from engine.captions import DOWNLOAD
from apps import lauki_current as l, slicer_current as s, spindrum_v03 as d
from apps import grainbox_current as g, stocksynth_current as k, stocksynth as k_old, clinamen as c, clinamen_native as cn
from apps import fishtank as f, txalaparta as t, ixilang as il

INTRO_V = "ixi audio — experimental music software and artistic research."
FORMATS_V = "Windows · macOS · Linux\nStandalone · VST3 · LV2 · AU"
POLY = "Three, five and seven hits. Three different cycle lengths."
COMMON = {
    INTRO_V: ("ixi audio — software musical experimental e investigación artística.",
              "ixi audio — tilraunakenndur tónlistarhugbúnaður og listrannsóknir.",
              "ixi audio — musika-software esperimentala eta ikerketa artistikoa."),
    FORMATS_V: ("Windows · macOS · Linux\nAutónomo · VST3 · LV2 · AU",
                "Windows · macOS · Linux\nSjálfstætt · VST3 · LV2 · AU",
                "Windows · macOS · Linux\nAutonomoa · VST3 · LV2 · AU"),
    POLY: ("Tres, cinco y siete golpes. Tres ciclos de distinta duración.",
           "Þrjú, fimm og sjö slög. Þrjár mislangar lotur.",
           "Hiru, bost eta zazpi kolpe. Iraupen desberdineko hiru ziklo."),
}

# Reuse the reviewed multilingual wording from the full scripts.
L_LAYERS, L_SPACE, L_GAP, L_LISTEN = l.LAYERS, l.SPACE, l.GAP, l.LISTEN
S_LOOPS, S_FIELD = s.LOOPS, s.FIELD
S_SLICE = "The white control node changes where the slices start."
S_LENGTH = "The black control node changes slice length."
S_PITCH = "The grey node controls pitch and its spread across layers."
S_AUTO = "Automatic box movement makes the sound evolve on its own."
D_PHASE, D_SPACE, D_TURN, D_LISTEN = d.PHASE, d.SPACE, d.TURN, d.LISTEN
G_DENSITY, G_POSITION, G_RATE, G_TWO, G_FIELD = g.C04, g.C03, g.C05, g.C09, g.FIELD
K_MIC, K_NEAR, K_AUTO, K_RANGE = k.C03, k.C04, k.C11, k.C06
C_SWERVE, C_THROW, C_PLATE, C_END = c.C02, c.C06, c.C09, c.C19
C_LISTEN = c.C18
F_SOUND, F_MOTION, F_TRAILS, F_END = f.C03, f.C05, f.C07, f.C12
F_LISTEN = f.C10
T_INTRO = "A musical partner that listens and replies to your phrases."
T_VIRTUAL = "Use the microphone or, as here, the virtual player."
T_SCORE = "Red: your hits. Blue: the machine’s replies."
T_TEMPO = "The machine follows the player’s tempo."
T_STYLE = "Try irregular phrases and silences."
T_IMITATION = "Imitation mode answers your phrases."
T_INTENT = "Intention mode makes its own proposals."
T_MEMORY = "Memory mode uses phrases learned while playing."
T_END = t.C12
TX_SHORT_TRANSLATIONS = {
    T_INTRO: ("Un compañero musical que escucha y responde a tus frases.",
              "Tónlistarfélagi sem hlustar og svarar hendingunum þínum.",
              "Zure esaldiak entzun eta erantzuten dituen musika-bidelaguna."),
    T_VIRTUAL: ("Usa el micrófono o, como aquí, el intérprete virtual.",
                "Notaðu hljóðnemann eða sýndarspilarann eins og hér.",
                "Erabili mikrofonoa edo, hemen bezala, txalapartari birtuala."),
    T_SCORE: ("Rojo: tus golpes. Azul: las respuestas de la máquina.",
              "Rautt: þín slög. Blátt: svör vélarinnar.",
              "Gorriz: zure kolpeak. Urdinez: makinaren erantzunak."),
    T_TEMPO: ("La máquina sigue el tempo del intérprete.",
              "Vélin fylgir hraða spilarans.",
              "Makinak txalapartariaren tempoari jarraitzen dio."),
    T_STYLE: ("Prueba frases irregulares y silencios.",
              "Prófaðu óreglulegar hendingar og þagnir.",
              "Probatu esaldi irregularrak eta hutsuneak."),
    T_IMITATION: ("El modo imitación responde a tus frases.",
                  "Eftirlíking svarar hendingunum þínum.",
                  "Imitazio moduak zure esaldiei erantzuten die."),
    T_INTENT: ("En el modo intención, la máquina propone sus propias frases.",
               "Í ásetningsstillingu kemur vélin með eigin tillögur.",
               "Asmoa moduan, makinak bere proposamenak egiten ditu."),
    T_MEMORY: ("El modo memoria usa frases aprendidas mientras tocas.",
               "Minnisstillingin nýtir hendingar sem lærst hafa í leiknum.",
               "Memoria moduak jotzean ikasitako esaldiak erabiltzen ditu."),
}


class VerticalMixin:
    vertical = True
    intro_caption = INTRO_V
    intro_seconds = 3
    focus_captions = ()

    social_url = 'www.ixi-audio.net'

    def start_capture(self):
        # Real capture coordinates; the virtual camera exists only in FFmpeg.
        q=getattr(self,'geo',None)
        if q is not None:
            x=(q.ax-q.x+q.aw/2)/q.w
            y=(q.ay-q.y+q.ah/2)/q.h
            rect=[(q.ax-q.x)//2*2,(q.ay-q.y)//2*2,q.aw//2*2,q.ah//2*2]
            if min(rect[:2])>=0 and min(rect[2:])>0 and rect[0]+rect[2]<=q.w//2*2 and rect[1]+rect[3]<=q.h//2*2:
                (self.diagnostic/'vertical-field.json').write_text(json.dumps(rect))
        else:x,y=getattr(self,"initial_camera",(.5,.5))
        self.camera_marks=[[0,x,y]]
        self.save_camera()
        super().start_capture()

    def save_camera(self):
        (self.diagnostic/'vertical-camera.json').write_text(json.dumps(self.camera_marks,indent=2))

    def camera(self, target, seconds=.85, wait=True, y=.5):
        if not hasattr(self,'camera_marks'):return
        target=min(1,max(0,float(target)));y=min(1,max(0,float(y)))
        last=self.camera_marks[-1]
        if abs(last[1]-target)<.015 and abs(last[2]-y)<.015:return
        now=max(self.elapsed(),last[0]+.001)
        self.camera_marks.extend([[now,last[1],last[2]],[now+seconds,target,y]])
        self.save_camera()
        if wait:self.hold(max(0,now+seconds-self.elapsed()))

    def camera_point(self, p, seconds=.65, wait=True):
        if not hasattr(self,'camera_marks'):return
        q=getattr(self,'geo',None)
        if q is None:self.camera(p[0]/self.size[0],seconds,wait,p[1]/self.size[1])
        else:self.camera((p[0]-q.x)/q.w,seconds,wait,(p[1]-q.y)/q.h)

    def field_view(self, fraction=.5, seconds=.85):
        q=self.geo
        self.camera_point((q.ax+fraction*q.aw,q.ay+q.ah/2),seconds)

    def drag(self,a,b,dur=2.2):
        # Native drags stay in view. Follow the actual destination while
        # the real xdotool drag is happening; never move the app itself.
        self.camera_point(a)
        self.camera_point(b,dur,False)
        return super().drag(a,b,dur)

    def ctrl(self,name):
        if hasattr(self,'camera_marks') and name in self.controls:
            self.camera_point(self.controls[name])
        return super().ctrl(name)


class LaukiVertical(VerticalMixin, l.LaukiRecorder):
    still_plan = (('layers',L_LAYERS,.85,1),('spatial-pad',L_SPACE,.64,1.15),('loop-gaps',L_GAP,.72,1.08),('field-left',L_LISTEN,.30,1.12),('field-right',L_LISTEN,.83,1.08))
    translations = dict(l.TRANSLATIONS, **COMMON)
    focus_captions = (L_LAYERS, L_SPACE, L_LISTEN)
    thumbnail_caption = L_SPACE
    def perform(self):
        self.begin('02-layers', L_LAYERS);self.camera_point(self.pad('B'));self.click_pad('B');self.hold(1.5);self.camera_point(self.pad('C'));self.click_pad('C');self.hold(1.5);self.camera_point(self.pad('D'));self.click_pad('D');self.hold(2);self.end_scene()
        self.begin('03-space', L_SPACE);self.move_pad('A',(.53,0));self.hold(1.5);self.move_pad('A',(.53,.58));self.hold(2);self.end_scene()
        self.begin('04-gaps', L_GAP);self.select_pad('B');self.amount('gap',.62);self.select_pad('C');self.amount('gap',.71);self.hold(4);self.end_scene()
        self.begin('05-listen', L_LISTEN);self.field_view(.32);self.hold(2);self.field_view(.70);self.hold(2);self.end_scene()
        self.begin('06-formats', FORMATS_V);self.hold(2);self.end_scene()
        self.begin('07-link', DOWNLOAD);self.hold(3);self.end_scene()


class SlicerVertical(VerticalMixin, s.SlicerRecorder):
    still_plan = (('loops',S_LOOPS,.65,1),('slice-start',S_SLICE,.72,1.15),('slice-length',S_LENGTH,.75,1.15),('pitch',S_PITCH,.78,1.12),('moving-layers',S_AUTO,.75,1))
    translations = dict(s.TRANSLATIONS, **COMMON)
    focus_captions = (S_LOOPS,S_SLICE,S_LENGTH,S_PITCH,S_AUTO,S_FIELD)
    thumbnail_caption = S_PITCH
    def perform(self):
        self.begin('02-loops', S_LOOPS);self.field_view(.25);self.hold(3);self.end_scene()
        self.begin('03-start', S_SLICE);self.field(s.NODES[0],(.72,.16));self.hold(2);self.end_scene()
        self.begin('04-length', S_LENGTH);self.field(s.NODES[1],(.25,.87));self.hold(2);self.end_scene()
        self.begin('05-pitch', S_PITCH);self.field(s.NODES[2],(.42,.34));self.hold(1);self.field((.42,.34),(.65,.62));self.hold(2);self.end_scene()
        self.begin('06-auto', S_AUTO);self.focus_field();self.key('a');self.field_view(.25);self.hold(2);self.field_view(.75);self.hold(2);self.key('a');self.end_scene()
        self.begin('07-listen', S_FIELD);self.field_view(.52);self.hold(3);self.end_scene()
        self.begin('08-formats', FORMATS_V);self.hold(2);self.end_scene()
        self.begin('09-link', DOWNLOAD);self.hold(3);self.end_scene()


class SpinDrumVertical(VerticalMixin, d.SpinDrumRecorder):
    still_plan = (('cycles-left',POLY,.38,1),('cycles-right',POLY,.87,1.1),('phase',D_PHASE,.75,1.15),('spatial-rhythm',D_SPACE,.82,1.12),('rhythm-field',D_LISTEN,.67,1))
    translations = dict(d.TRANSLATIONS, **COMMON)
    focus_captions = (POLY,D_PHASE,D_SPACE,D_LISTEN)
    thumbnail_caption = POLY
    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        state['samples']=[{'path':str(self.sounds[name]),'name':self.sounds[name].name} for name in ('bass','metal','crackle')]
        first=state['spins'][0]
        state['spins']=[first, dict(first,x=d.B[0],y=d.B[1],squares=5,turnBeats=3,sample=1,phase=.17,volumeDb=-8),
                        dict(first,x=d.C[0],y=d.C[1],squares=7,turnBeats=5,sample=2,phase=.41,volumeDb=-9)]
        self.layout.write_text(json.dumps(state,indent=2))
    def perform(self):
        self.begin('02-cycles', POLY);self.field_view(.25);self.hold(2);self.field_view(.70);self.hold(2);self.end_scene()
        self.begin('03-phase', D_PHASE);self.camera_point(self.geo.point(d.C));self.hold_spin(d.C,.91);self.hold(2);self.camera_point(self.geo.point(d.A));self.hold_spin(d.A,1.37);self.hold(3);self.end_scene()
        self.begin('04-space', D_SPACE);self.select(d.A);self.drag(self.geo.point(d.A),self.geo.point(d.A_MOVED));self.select(d.B);self.drag(self.geo.point(d.B),self.geo.point(d.B_MOVED));self.hold(3);self.end_scene()
        self.begin('05-turn', D_TURN);self.select(d.B_MOVED);self.turn(6);self.hold(4);self.end_scene()
        self.begin('06-listen', D_LISTEN);self.deselect();self.field_view(.50);self.hold(4);self.end_scene()
        self.begin('07-formats', FORMATS_V);self.hold(2);self.end_scene()
        self.begin('08-link', DOWNLOAD);self.hold(3);self.end_scene()


class GrainBoxVertical(VerticalMixin, g.GrainBoxRecorder):
    still_plan = (('density',G_DENSITY,.77,1.12),('position',G_POSITION,.76,1.15),('second-cloud',G_TWO,.85,1.1),('cloud-a',G_FIELD,.30,1),('cloud-b',G_FIELD,.83,1))
    translations = dict(g.TRANSLATIONS, **COMMON)
    focus_captions = (G_DENSITY,G_POSITION,G_RATE,G_FIELD)
    thumbnail_caption = G_FIELD
    def perform(self):
        self.begin('02-density', G_DENSITY);self.box(0,0,(.72,.38));self.hold(1);self.box(0,0,(.40,.86));self.hold(2);self.end_scene()
        self.begin('03-position', G_POSITION);self.box(0,4,(.74,.28));self.hold(3);self.end_scene()
        self.begin('04-rate', G_RATE);self.box(0,2,(.34,.30));self.hold(3);self.end_scene()
        self.begin('05-second-space', G_TWO);self.x('mousemove',*self.geo.point(1,(.94,.92)),'click','--repeat',2,1);self.ctrl('space_b');self.ctrl('space_on');self.box(1,0,(.45,.64));self.hold(4);self.end_scene()
        self.begin('06-clouds', G_FIELD);self.field_view(.25);self.hold(2);self.field_view(.75);self.hold(2);self.end_scene()
        self.begin('07-formats', FORMATS_V);self.hold(2);self.end_scene()
        self.begin('08-link', DOWNLOAD);self.hold(3);self.end_scene()


class StockSynthSocial(VerticalMixin):
    still_plan = (('microphone-left',K_MIC,.32,1),('microphone-right',K_MIC,.82,1.12),('proximity',K_NEAR,.70,1.15),('range',K_RANGE,.72,1.05),('auto-movement',K_AUTO,.60,1))
    translations = dict(k.TRANSLATIONS, **COMMON)
    focus_captions = (K_MIC,K_NEAR)
    thumbnail_caption = K_MIC
    def glide(self,a,b,duration):
        self.camera_point(self.geo.point(b),duration,False)
        return super().glide(a,b,duration)
    def perform(self):
        self.begin('02-mic', K_MIC);self.visit((.24,.47),(.47,.67),(.70,.56));self.end_scene()
        self.begin('03-near', K_NEAR);self.visit((.43,.57),(.32,.54));self.end_scene()
        self.begin('04-range', K_RANGE);self.ctrl('range_high');self.hold(4);self.end_scene()
        self.begin('05-auto', K_AUTO);self.ctrl('auto_on');self.field_view(.30);self.hold(3);self.field_view(.70);self.hold(3);self.ctrl('auto_off');self.ctrl('centre');self.mic=(.5,.5);self.field_view(.5);self.end_scene()
        self.begin('06-formats', FORMATS_V);self.hold(2);self.end_scene()
        self.begin('07-link', DOWNLOAD);self.hold(3);self.end_scene()


class StockSynthVertical(StockSynthSocial, k.StockSynthRecorder):
    pass

class StockSynthV021Vertical(StockSynthSocial, k_old.StockSynthRecorder):
    pass

# Native Clinamen: the camera follows the actual circles/handles, then
# shows two areas of the autonomous field. No browser or injected JS.
CN_ENCOUNTERS, CN_PROXIMITY, CN_VECTORS = cn.ENCOUNTERS, cn.PROXIMITY, cn.VECTORS
CN_SWERVE, CN_LISTEN = cn.SWERVE, cn.LISTEN

class ClinamenVertical(VerticalMixin, cn.ClinamenRecorder):
    still_plan = (('encounters',CN_ENCOUNTERS,.72,1.08),('proximity',CN_PROXIMITY,.81,1.12),
                  ('vectors',CN_VECTORS,.78,1.12),('field-left',CN_LISTEN,.30,1.10),('field-right',CN_LISTEN,.85,1.10))
    translations = dict(cn.TRANSLATIONS, **COMMON)
    thumbnail_caption = CN_SWERVE

    def perform(self):
        self.begin('02-encounters',CN_ENCOUNTERS);self.field_view(.39);self.hold(3);self.end_scene()
        self.begin('03-proximity',CN_PROXIMITY);self.circle(0,(.49,.53),1.4);self.hold(2);self.circle(0,(.12,.82),1.4);self.hold(1);self.circle(0,(.39,.60),1.4);self.hold(2);self.end_scene()
        self.begin('04-vectors',CN_VECTORS);self.vector(2,2.1,65,1.4);self.hold(2);self.end_scene()
        self.begin('05-swerve',CN_SWERVE);self.release();self.field_view(.42);self.hold(6);self.end_scene()
        self.begin('06-listen',CN_LISTEN);self.field_view(.28);self.hold(2.5);self.field_view(.72);self.hold(3);self.end_scene()
        self.begin('07-formats',FORMATS_V);self.hold(2);self.end_scene()
        self.begin('08-link',DOWNLOAD);self.hold(3);self.end_scene()


class ClinamenWebVertical(VerticalMixin, c.ClinamenRecorder):
    still_plan = (('encounters',C_SWERVE,.38,1.1),('travelling-circles',C_THROW,.77,1.15),('resonant-plate',C_PLATE,.82,1),('field-left',C_LISTEN,.32,1.12),('field-right',C_LISTEN,.83,1.1))
    translations = dict(c.TRANSLATIONS, **COMMON)
    thumbnail_caption = C_THROW
    def perform(self):
        self.begin('02-swerve', C_SWERVE);self.camera(.22,1.2);self.hold(2);self.camera(.57,1.2);self.hold(2);self.end_scene()
        self.begin('03-throw', C_THROW);self.pad(0);self.camera_point(self.coords(0,'circle')[:2]);self.drag_part(0,'circle',.68,.37,throw=True);self.camera(.52,1.2);self.hold(4);self.end_scene()
        self.begin('04-plate', C_PLATE);self.pad(1);self.camera(.88);self.source('Lines');self.knob('motionSliders','Reach',410);self.ensure_sound();self.knob('plateSliders','Amount',.84);self.hold(5);self.end_scene()
        self.begin('05-listen', C_LISTEN);self.deselect();self.camera(.25,1.2);self.hold(2);self.camera(.58,1.2);self.hold(2);self.end_scene()
        self.begin('06-link', C_END);self.hold(5);self.end_scene()



class FishTankVertical(VerticalMixin, f.FishTankRecorder):
    still_plan = (('polygons-left',F_SOUND,.34,1.15),('polygons-right',F_SOUND,.84,1.18),('motion-controls',F_MOTION,.66,1),('trails-controls',F_TRAILS,.75,1),('traces',F_LISTEN,.84,1.2))
    translations = dict(f.TRANSLATIONS, **COMMON)
    thumbnail_caption = F_LISTEN
    social_url = 'enrike.ixi-audio.net/FishTank'

    def prepare_page(self):
        super().prepare_page()
        self.tap('#start');self.page.locator('#help').wait_for(state='hidden')
        self.slider('#num',60);self.slider('#size',40);self.slider('#movement',65)
        self.reveal()
        if self.page.locator('#audioEnable').get_attribute('aria-pressed')!='true':self.tap('#audioEnable')
        self.verify_audio_route()
        # Start with the real controls fading away, so the first frame is
        # about the moving objects rather than a menu.
        self.hold(5.8)

    def camera_control(self, selector):
        self.reveal()
        # Measure the actual slider and its label, rather than assuming
        # that new versions of FishTank use the same control positions.
        center=self.page.locator(selector).evaluate("""e => {
            const r=(e.closest('.param') || e.closest('label') || e).getBoundingClientRect();
            return Math.max(0,Math.min(1,(r.left+r.width/2)/innerWidth));
        }""")
        self.camera(center)

    def perform(self):
        self.begin('02-resonances', F_SOUND)
        self.camera(.24,1.3);self.hold(3);self.camera(.72,1.5);self.hold(2);self.end_scene()
        self.begin('03-motion', F_MOTION)
        self.camera_control('#movement');self.slider('#movement',45,1.5);self.hold(1)
        self.camera_control('#rotation');self.slider('#rotation',12,1.5);self.hold(1.5);self.end_scene()
        self.begin('04-trails', F_TRAILS)
        self.camera_control('#trailsLabel')
        if not self.page.locator('#trails').is_checked():self.tap('#trailsLabel')
        self.camera_control('#trailDuration');self.slider('#trailDuration',690,1.5);self.hold(3);self.end_scene()
        self.begin('05-listen', F_LISTEN)
        self.camera(.30,1.5);self.hold(2.5);self.camera(.70,1.5);self.hold(2);self.end_scene()
        self.begin('06-link', F_END);self.camera(.50,1.7);self.hold(3.3);self.end_scene()


# ixi lang: a narrower real desktop viewport, with full-bleed
# close-ups of the editor and agent activity, rather than a tiny whole UI.
IL_CYCLES, IL_MELODY, IL_REWRITE = il.C03, il.C04, il.C06
IL_FUTURE, IL_LISTEN, IL_END = il.C10, il.C11, il.C_END

class IxiLangVertical(VerticalMixin, il.IxiLangRecorder):
    size=(900,720)
    initial_camera=(.22,.5)
    social_url=il.C_END
    translations=dict(il.TRANSLATIONS, **COMMON)
    thumbnail_caption=IL_FUTURE
    still_plan=(('unequal-cycles',IL_CYCLES,.77,1.05),('melody-code',IL_MELODY,.82,1.08),
                ('rewritten-score',IL_REWRITE,.82,1.06),('future-code',IL_FUTURE,.48,1.02),
                ('active-agents',IL_LISTEN,.75,1.12))

    def perform(self):
        self.begin('02-cycles',IL_CYCLES);self.code(il.IRON);self.hold(3);self.end_scene()
        self.begin('03-melody',IL_MELODY);self.code(il.WOOD,il.REVERB);self.hold(3);self.end_scene()
        self.begin('04-rewrite',IL_REWRITE);self.code(il.SHIFT,il.REVERSE);self.hold(3);self.end_scene()
        self.begin('05-future',IL_FUTURE);self.start_future(il.FUTURE_SHORT);self.hold(3);self.end_scene()
        self.begin('06-listen',IL_LISTEN);self.camera(.78,.75);self.hold(6);self.proof();self.end_scene()
        self.begin('07-link',IL_END);self.hold(4);self.end_scene()


class TxalapartaVertical(VerticalMixin, t.TxalapartaRecorder):
    still_plan = (('virtual-player',T_VIRTUAL,.65,1),('score',T_SCORE,.68,1),
                  ('tempo',T_TEMPO,.35,1),('answer-mode',T_INTENT,.38,1),
                  ('memory',T_MEMORY,.36,1))
    translations = dict(t.TRANSLATIONS, **COMMON, **TX_SHORT_TRANSLATIONS)
    thumbnail_caption = T_SCORE
    social_url = 'enrike.ixi-audio.net/Txalaparta'
    intro_caption = T_INTRO
    intro_seconds = 4
    vertical_captions = True
    # 3:5 real mobile viewport scales exactly to 1080x1800. The remaining
    # 120 px is reserved for the short Basque subtitles, never over the UI.
    size = (390,650)

    def prepare_page(self):
        super().prepare_page()
        # Txalaparta sends the virtual player independently of the visible
        # Vol control. Reserve 12 dB on their combined speaker output before
        # starting the audio context, without touching the detector input.
        if self.page.evaluate("Boolean(window.TxalaApp && TxalaApp.ctx)"):
            raise RuntimeError('Txalaparta audio started before capture gain could be installed.')
        self.reserve_playback_headroom(.25)
        self.tap('#bStart');self.page.locator('#start').wait_for(state='hidden',timeout=45000)
        self.page.wait_for_function("window.TxalaApp && TxalaApp.ctx && TxalaApp.ctx.state === 'running' && TxalaApp.setName",timeout=45000)
        self.page.keyboard.press('Shift+V');self.page.locator('#vpCard').wait_for(state='visible')
        self.select('#vStyle','steady')
        if not self.page.locator('#vDirect').is_checked():self.tap('#vDirect')
        self.tap('#bVP');self.verify_audio_route();self.verify_playback_headroom(min_connections=3);self.scroll_top()
        self.page.wait_for_function("TxalaApp.LOG.human.length >= 4 && TxalaApp.LOG.machine.length >= 2",timeout=45000)

    def show(self,selector):
        # Scroll real responsive controls into view, without changing CSS
        # or inventing a phone UI. Allow time for the viewer to read them.
        self.page.locator(selector).evaluate("(e)=>(e.closest('.card') || e).scrollIntoView({block:'start',behavior:'smooth'})")
        self.hold(.9)

    def perform(self):
        self.begin('02-player', T_VIRTUAL);self.show('#vpCard');self.hold(4);self.scroll_top();self.end_scene()
        self.begin('03-score', T_SCORE);self.hold(3);self.range('#scZoom',9,1.1);self.hold(4);self.end_scene()
        self.begin('04-tempo', T_TEMPO);self.show('#vpCard');self.range('#vBpm',82,1.4);self.hold(2);self.scroll_top();self.hold(4);self.end_scene()
        self.begin('05-style', T_STYLE);self.show('#vpCard');self.select('#vStyle','varied');self.hold(2);self.scroll_top();self.hold(4);self.end_scene()
        self.begin('06-imitation', T_IMITATION);self.show('#pMode');self.select('#pMode','imitation');self.hold(2);self.scroll_top();self.hold(4);self.end_scene()
        self.begin('07-intention', T_INTENT);self.show('#pMode');self.select('#pMode','intent');self.range('#pInit',.8,.8);self.hold(2);self.scroll_top();self.hold(4);self.end_scene()
        self.begin('08-memory', T_MEMORY);self.select('#pMode','markov1');self.show('#memInfo');self.hold(3);self.scroll_top();self.hold(4);self.proof();self.end_scene()
        self.begin('09-link', T_END);self.hold(4);self.end_scene()


PROFILES = {'lauki':LaukiVertical,'slicer':SlicerVertical,'spindrum':SpinDrumVertical,
            'grainbox':GrainBoxVertical,'stocksynth':StockSynthVertical,'stocksynth-v021':StockSynthV021Vertical,'clinamen':ClinamenVertical,
            'fishtank':FishTankVertical,'txalaparta':TxalapartaVertical,'clinamen-web':ClinamenWebVertical,'ixilang':IxiLangVertical}
