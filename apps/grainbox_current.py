"""Current GrainBox main source (version number still 0.1.0).
Updated panel and performance; keep the original release profile separately.
"""
from engine.captions import INTRO, FORMATS, DOWNLOAD
from engine.util import sleep
from .grainbox import (GrainBoxRecorder as LegacyRecorder, Geometry as OldGeometry, TRANSLATIONS as OLD_TRANSLATIONS,
                       TITLE, DESCRIPTION, C02,C03,C04,C05,C06,C07,C08,C09,C10,C11,C13, self_test as test_old)
from ._native import FoldingCards

RESAMPLE = "Record the combined output with Sampling Gain, and granulate it again in space B."
FIELD = "Two independent clouds of grains become one constantly evolving sound."
TRANSLATIONS = dict(OLD_TRANSLATIONS)
TRANSLATIONS.update({
 RESAMPLE:["Graba la salida conjunta con la ganancia de muestreo y vuelve a granularizarla en el espacio B.","Taktu sameiginlega úttakið upp með Sampling Gain og kornavinnðu það aftur á svæði B.","Grabatu bi eremuen irteera Sampling Gain kontrolarekin, eta bihurtu grano berriro B eremuan."],
 FIELD:["Dos nubes de granos independientes se convierten en un sonido en constante evolución.","Tvö sjálfstæð kornaský verða að einu síbreytilegu hljóði.","Bi grano-hodei independente etengabe garatzen den soinu bakar bihurtzen dira."],
})

class Geometry(OldGeometry):
    panel_height=470

    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open={'sampling':False,'sessions':False,'settings':True}

    def controls(self):
        # InspectorContent::resized() in current main; the space card never folds.
        sampling=260
        sessions=sampling+(137 if self.open['sampling'] else 30)+6
        settings=sessions+(82 if self.open['sessions'] else 30)+6
        total=settings+(149 if self.open['settings'] else 30)+6
        self.right=self.ex+self.ew-18-(8 if self.ah<total else 0)
        L,R=self.left,self.right;P=self.panel
        top=self.ex+self.ew-14
        c={'load':P(L+58,110),'space_a':P(L+69,46),'space_b':P(L+107,46),
           'space_on':P(R-18,46),'sample':P(R-25,81),'region_end':P(R-3,167),'grid':P(L+75,235),
           'scale':P((L+142+R)/2,235),'sampling':P(L+45,sampling+15),
           'sessions':P(L+45,sessions+15),'settings':P(L+45,settings+15),
           'rec_wav':(top-40-40-60-64,self.ey+22),'panel':(top-40-16,self.ey+22)}
        if self.open['sampling']:
            c.update(source=P(R-20,sampling+39),threshold_off=P(L+60,sampling+87),
                     record=P((L+R)/2,sampling+116))
        if self.open['sessions']:
            c.update(session=P(L+95,sessions+39),import_session=P(R-25,sessions+39),save=P(R-76,sessions+39))
        return c

class GrainBoxRecorder(FoldingCards,LegacyRecorder):
    version='main (post-v0.1.0)'
    geometry_class=Geometry
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS

    def prepare_app(self):
        self.geo.validate()
        self.card('settings',False);self.card('sessions',True)
        self.ctrl('import_session');self.choose(self.layout);sleep(3)
        self.card('sessions',False);self.click(self.geo.point(0,(.94,.92)));self.key('space')
        sleep(2);self.snapshot('00-playing')

    def perform(self):
        self.begin('02-title',C02);self.hold(7);self.end_scene()
        self.begin('03-position',C03);self.box(0,4,(.74,.28),3);self.hold(2);self.box(0,4,(.61,.28),2.3);self.hold(3);self.end_scene()
        self.begin('04-density',C04);self.box(0,0,(.72,.38));self.hold(3)
        self.box(0,0,(.40,.86),3.0);self.hold(5);self.end_scene()
        self.begin('05-rate',C05);self.box(0,2,(.34,.63));self.hold(3);self.box(0,2,(.34,.30),2.6);self.hold(4);self.end_scene()
        self.begin('06-random',C06);self.box(0,1,(.22,.81));self.hold(1.5);self.box(0,3,(.22,.59));self.hold(1.5);self.box(0,5,(.20,.38));self.hold(4);self.end_scene()
        self.begin('07-stereo',C07);self.box(0,6,(.86,.45),3);self.hold(6);self.end_scene()
        self.begin('08-reverb',C08);self.box(0,7,(.82,.29));self.hold(3);self.box(0,8,(.44,.19));self.hold(1.5);self.box(0,9,(.60,.19));self.hold(4);self.end_scene()
        self.begin('09-second-space',C09);self.x('mousemove',*self.geo.point(1,(.94,.92)),'click','--repeat',2,1);self.ctrl('space_b');self.ctrl('space_on')
        self.box(1,0,(.45,.64));self.hold(6);self.end_scene()
        self.begin('10-region-grid',C10);self.drag(self.controls['region_end'],(round(self.geo.left+.76*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2)
        self.box(1,4,(.72,.28));self.hold(2);self.ctrl('space_a');self.select_combo('grid',3,4);self.hold(7);self.end_scene()
        self.begin('11-two-spaces',C11);self.box(0,0,(.45,.82));self.hold(3);self.ctrl('space_b');self.box(1,0,(.50,.72));self.hold(12);self.end_scene()
        self.begin('12-resample',RESAMPLE);self.ctrl('space_b');self.card('sampling',True);resampled=self.record_resample(7);self.card('sampling',False)
        self.box(1,4,(.53,.28));self.box(1,0,(.36,.63));self.hold(3);self.end_scene()
        self.begin('13-field',FIELD);self.ctrl('panel');self.hold(17);self.end_scene()
        self.begin('14-formats',FORMATS);self.hold(7);self.end_scene()
        self.begin('15-download',DOWNLOAD);self.hold(5);self.end_scene();self.close_capture()
        self.post_capture_check(lambda:self.proof(self.save_native(),resampled),lambda:self.ctrl('panel'))

def self_test(folder):
    test_old(folder)
    g=Geometry(259,95,1288,854)
    for card in ('settings','sampling','sessions'):
        g.open={k:k==card for k in g.open}
        assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
