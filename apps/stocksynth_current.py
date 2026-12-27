"""StockSynth v0.3.0: current folding inspector and spatial performance."""
from engine.captions import INTRO, FORMATS, DOWNLOAD, FORMAT_DESCRIPTION
from engine.util import sleep
from .stocksynth import (StockSynthRecorder as LegacyRecorder, Geometry as OldGeometry,
    TRANSLATIONS as OLD_TRANSLATIONS, C02, C03, C04, C05, C06, C11,
    BOXES, MIC, MOVED, self_test as test_old)
from ._native import FoldingCards

STUTTER = "Stutter mode turns the same sounds into rapid, repeating textures."
LOOP = "Loop mode lets the longer sample textures overlap again."
LISTEN = "The spatial arrangement becomes a composition that keeps changing."
TRANSLATIONS = dict(OLD_TRANSLATIONS)
TRANSLATIONS.update({
    STUTTER: ["El modo Stutter convierte los mismos sonidos en texturas rápidas y repetitivas.",
              "Stutter-stillingin breytir sömu hljóðum í hraða, endurtekna hljóðáferð.",
              "Stutter moduak soinu berak testura azkar eta errepikakor bihurtzen ditu."],
    LOOP: ["El modo Loop vuelve a superponer las texturas más largas de las muestras.",
           "Loop-stillingin lætur lengri áferð hljóðsýnanna skarast aftur.",
           "Loop moduak laginen testura luzeagoak berriro gainjartzen ditu."],
    LISTEN: ["La disposición espacial se convierte en una composición en continua transformación.",
             "Rýmisskipanin verður að tónverki sem er sífellt að breytast.",
             "Espazio-antolaketa etengabe aldatzen den konposizio bihurtzen da."],
})

class Geometry(OldGeometry):
    # InspectorContent::resized, StockSynth v0.3.0. Sampling and Sessions
    # start folded in a fresh configuration. Settings starts open.
    panel_height=510

    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open={'sampling':False,'sessions':False,'settings':True}

    def controls(self):
        sampling=385
        sessions=sampling+(137 if self.open['sampling'] else 30)+6
        settings=sessions+(82 if self.open['sessions'] else 30)+6
        total=settings+(253 if self.open['settings'] else 30)+6
        self.right=self.ex+self.ew-18-(8 if self.ah<total else 0)
        L,R=self.left,self.right
        P=self.panel
        # The range slider ends before the value label. The sound selector
        # now offers only Stutter and Loop; Gap loop is legacy session data.
        c={'range_low':P(L+70,168),'range_high':P(R-52,168),
           'auto_on':P(R-19,192),'auto_off':P(R-57,192),
           'centre':P(L+(R-L-6)/4,218),
           'stutter':P(L+50+(R-L-50)/4,283),
           'loop':P(L+50+3*(R-L-50)/4,283),
           'sampling':P(L+45,sampling+15),
           'sessions':P(L+45,sessions+15),
           'settings':P(L+45,settings+15)}
        if self.open['sessions']:
            c.update(import_session=P(R-25,sessions+39),save=P(R-76,sessions+39))
        return c

class StockSynthRecorder(FoldingCards,LegacyRecorder):
    version='v0.3.0';geometry_class=Geometry
    min_height=835
    translations=TRANSLATIONS
    description=('StockSynth is a spatial sound instrument by ixi audio. Move a virtual microphone through sixteen sound boxes, explore pitch and stereo position, switch between rhythmic stutter and overlapping loops, and let the field play itself. A native recreation of an ixi audio instrument first made in 2004. '+FORMAT_DESCRIPTION+'\n\nDownload: https://github.com/enrike/StockSynth/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')

    def prepare_app(self):
        self.geo.validate()
        self.card('sessions',True)
        self.snapshot('00-import-controls')
        self.ctrl('import_session')
        try:
            self.choose(self.layout)
        except RuntimeError as exc:
            self.snapshot('00-import-failed')
            raise RuntimeError('StockSynth v0.3.0 session import failed. Check diagnostics/00-import-controls.png and the binary version; for v0.2.1 use stocksynth-v021.') from exc
        sleep(3)
        self.card('sessions',False)
        self.snapshot('00-loaded-layout')
        # Escape restores editor keyboard focus without stopping sound.
        # Space is the real native play shortcut in this version.
        self.key('Escape');self.key('space')
        sleep(2);self.snapshot('00-playing')

    def perform(self):
        self.begin('02-title',C02);self.hold(6);self.end_scene()
        self.begin('03-mic',C03);self.visit((.24,.47),(.47,.67),(.70,.56),(.55,.53));self.hold(2);self.end_scene()
        self.begin('04-proximity',C04);self.visit((.43,.57),(.32,.54),(.37,.52));self.hold(3);self.end_scene()
        self.begin('05-position',C05);self.move_box(BOXES[9],(.50,.62));self.hold(2);self.move_box((.50,.62),MOVED);self.hold(4);self.end_scene()
        self.begin('06-range',C06);self.ctrl('range_low');self.hold(3);self.ctrl('range_high');self.hold(4);self.end_scene()
        self.begin('07-stutter',STUTTER);self.ctrl('stutter');self.visit((.62,.55),(.70,.52));self.hold(4);self.end_scene()
        self.begin('08-loop',LOOP);self.ctrl('loop');self.hold(8);self.end_scene()
        self.begin('09-auto',C11);self.ctrl('auto_on');self.hold(12);self.end_scene()
        self.begin('10-listen',LISTEN);self.hold(10);self.end_scene()
        self.begin('11-formats',FORMATS);self.ctrl('auto_off');self.ctrl('centre');self.mic=(.5,.5);self.hold(7);self.end_scene()
        self.begin('12-download',DOWNLOAD);self.hold(5);self.end_scene()

def self_test(folder):
    test_old(folder)
    g=Geometry(259,26,1288,994);g.validate()
    closed=g.controls()
    assert 'import_session' not in closed and closed['sessions']==g.panel(g.left+45,436)
    g.open['sessions']=True
    opened=g.controls()
    assert opened['import_session']==g.panel(g.right-25,460)
    assert opened['settings'][1]-closed['settings'][1]==52
    assert opened['range_low']==closed['range_low']
    for state in (False,True):
        g.open['sampling']=state
        c=g.controls()
        assert c['import_session'][1]==g.ay+460+(107 if state else 0)
        assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in c.values())
