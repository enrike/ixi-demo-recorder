"""Clinamen JUCE (current main): proximity synthesis and moving trajectories.
All sound comes from the actual standalone; the JSON is only its initial state.
"""
import json
import math
from engine.captions import INTRO, FORMATS, FORMAT_TRANSLATIONS, FORMAT_DESCRIPTION, DOWNLOAD
from engine.recorder import Recorder
from engine.util import sleep
from ._native import PanelGeometry

TITLE = "Clinamen — a field of sonic encounters | ixi audio"
DESCRIPTION = ("Clinamen is a spatial musical instrument in which moving circles generate sound through proximity. "
               "Explore sustained tones, breath, metallic resonances and trajectories that evolve into an autonomous composition. "
               + FORMAT_DESCRIPTION + "\nhttps://www.ixi-audio.net/")

ENCOUNTERS = "Clinamen turns encounters between circles into sound."
SOURCES = "Lines, breath, spectral tones and metallic resonances share the same field."
PROXIMITY = "Bring circles together to intensify the sound; separate them to let it recede."
SPACE = "Height changes pitch; horizontal motion changes the stereo position."
VECTORS = "The handles set each circle’s direction and speed."
PLATE = "The resonant plate lets the individual sounds ring together."
SWERVE = "Release the frozen circles: independent trajectories create new encounters."
EDGES = "Switch from bouncing at the edges to wrapping around the field."
LISTEN = "A landscape of shifting pitches, encounters and resonances plays itself."
TRANSLATIONS = {
    INTRO: ("ixi audio es un proyecto de software musical experimental e investigación artística.",
            "ixi audio er verkefni um tilraunakenndan tónlistarhugbúnað og listrannsóknir.",
            "ixi audio musika-software esperimentaleko eta ikerketa artistikoko proiektua da."),
    ENCOUNTERS: ("Clinamen convierte los encuentros entre círculos en sonido.",
                 "Clinamen breytir fundum hringjanna í hljóð.",
                 "Clinamenek zirkuluen arteko topaketak soinu bihurtzen ditu."),
    SOURCES: ("Líneas, respiraciones, tonos espectrales y resonancias metálicas comparten el mismo espacio.",
              "Línur, andardráttur, litrófstónar og málmkenndur hljómur deila sama svæði.",
              "Lerroek, arnasek, tonu espektralek eta erresonantzia metalikoek eremu bera partekatzen dute."),
    PROXIMITY: ("Acerca los círculos para intensificar el sonido; sepáralos para que se atenúe.",
                "Færðu hringina saman til að styrkja hljóðið; sundur til að deyfa það.",
                "Hurbildu zirkuluak soinua indartzeko; urrundu ahultzeko."),
    SPACE: ("La altura cambia la afinación; el movimiento horizontal cambia la posición estéreo.",
            "Hæðin breytir tónhæðinni; lárétt hreyfing breytir staðsetningu í víðómi.",
            "Altuerak tonua aldatzen du; mugimendu horizontalak estereo-kokapena."),
    VECTORS: ("Los vectores determinan la dirección y velocidad de cada círculo.",
              "Handföngin stýra stefnu og hraða hvers hrings.",
              "Bektoreek zirkulu bakoitzaren norabidea eta abiadura ezartzen dituzte."),
    PLATE: ("La placa resonante hace que los sonidos individuales resuenen juntos.",
            "Ómplatan lætur einstök hljóð óma saman.",
            "Erresonantzia-plakak soinu bakoitzari besteekin batera durundi egiten uzten dio."),
    SWERVE: ("Libera los círculos inmóviles: las trayectorias independientes crean nuevos encuentros.",
             "Slepptu kyrrstæðu hringjunum: óháðar brautir skapa nýja fundi.",
             "Askatu geldirik dauden zirkuluak: ibilbide independenteek topaketa berriak sortzen dituzte."),
    EDGES: ("Cambia el rebote en los bordes por la reaparición en el lado opuesto.",
            "Láttu hringina birtast við gagnstæða brún í stað þess að skoppa af brúnunum.",
            "Ertzetan errebotatu ordez, zirkuluak aurkako ertzetik agerrarazi."),
    LISTEN: ("Un paisaje de tonos cambiantes, encuentros y resonancias suena por sí solo.",
             "Landslag breytilegra tóna, funda og óms hljómar af sjálfu sér.",
             "Tonu aldakorren, topaketen eta erresonantzien paisaiak bere kabuz jotzen du."),
    FORMATS: FORMAT_TRANSLATIONS,
    DOWNLOAD: ("Descarga en www.ixi-audio.net.", "Sæktu á www.ixi-audio.net.", "Deskargatu www.ixi-audio.net helbidean."),
}

# Coordinates are fractions of the real field, not the complete window.
# Separate anchor squares and circle centres allow deterministic held gestures.
PAD_SPECS = (
    ("lines",45, (.18,.70),(.40,.62),-.4363,45,-2,dict(tone=.1,glide=.8)),
    ("lines",57, (.78,.30),(.62,.42),2.618,38,-5,dict(tone=.05,glide=.85,detune=6)),
    ("breath",57,(.50,.14),(.55,.28),1.1345,42,-7,dict(bands="scale",shimmer=.3)),
    ("spectral",45,(.32,.36),(.34,.45),.3491,34,-6,dict(bands="harm",shimmer=.15)),
    ("klang",45,(.66,.76),(.52,.70),-1.9199,60,-4,dict(partials=6,harmonic=.3,decay=.9,attack=.3)),
    ("klang",57,(.86,.58),(.70,.60),3.4034,72,-5,dict(partials=5,harmonic=.6,decay=.95,attack=.1)),
)

def make_layout(path):
    pads=[]
    for source,note,(hx,hy),(x,y),ha,hm,vol,extra in PAD_SPECS:
        pads.append(dict(source=source,note=note,hx=hx,hy=hy,x=x,y=y,
                         ha=ha,hm=hm,volDb=vol,sx=1,sy=1,muted=False,locked=False,**extra))
    data=dict(app="Clinamen",schema=2,mode="pads",backgroundColor="#ffffff",
              vol=.65,bounce=True,freeze=True,samples=[],pads=pads,
              settings=dict(speed=.65,reach=290,pitchMin=-12,pitchMax=12,
                            grid="scale",scale="minpenta",plate=.30,plateSize=.75,plateRing=.75,plateDamp=.25))
    path.write_text(json.dumps(data,indent=2),encoding="utf-8")
    return data


class Geometry(PanelGeometry):
    # PluginEditor::resized; the field includes the pixel next to the panel.
    panel_height=440
    cards=("pad","source","control","motion","plate","sampling","sessions","settings")
    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.aw=self.ew-self.pw
        self.panel_x=self.ax+self.aw

    def point(self,p):
        return round(self.ax+p[0]*self.aw),round(self.ay+p[1]*self.ah)

    def handle(self,anchor,angle,length):
        x,y=self.point(anchor)
        radius=(20+length)*self.ah/600
        return round(x+math.cos(angle)*radius),round(y+math.sin(angle)*radius)

    def controls(self):
        # CardStack: GAP=6, SIDE=8; FoldHead closed=30, open header=28.
        # Fold the first five cards successively from top to bottom before
        # opening Sessions. Sampling and Sessions are initially closed.
        c={name:(self.panel_x+23,self.ay+6+36*i+15) for i,name in enumerate(self.cards)}
        session_top=6+36*6
        right=self.ex+self.ew-18
        c["import_session"]=(right-25,self.ay+session_top+28+11)
        # With Sessions closed and Plate open alone, Amount is its first row.
        L=self.panel_x+19+44+6; R=right-52-6
        c["plate_low"]=(round(L+.30*(R-L)),self.ay+6+36*4+28+10)
        c["plate_high"]=(round(L+.78*(R-L)),c["plate_low"][1])
        return c


class ClinamenRecorder(Recorder):
    app_name="Clinamen"
    version="current JUCE main (0.1.0)"
    geometry_class=Geometry
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS
    thumbnail_caption=SWERVE

    def prepare_files(self):
        self.layout=self.home/"Documents"/"Clinamen-performance.json"
        state=make_layout(self.layout)
        self.pads=state["pads"]
        (self.diagnostic/"initial-session.json").write_text(json.dumps(state,indent=2),encoding="utf-8")

    def prepare_app(self):
        self.geo.validate()
        # The app opens playing. Do not toggle Play or Space (Space is
        # Bounce/Wrap). The loaded session deliberately freezes movement.
        for card in self.geo.cards[:5]:
            self.ctrl(card);sleep(.18)
        self.ctrl("sessions");sleep(.3)
        self.snapshot("00-import-controls")
        self.ctrl("import_session");self.choose(self.layout);sleep(2)
        self.ctrl("sessions");sleep(.35)
        self.ctrl("plate");sleep(.35)
        self.key("Escape")
        self.snapshot("00-playing-layout")

    def circle(self,index,dest,dur=2.2):
        p=self.pads[index]
        # C makes the circle win hit-testing over coincident handles/squares.
        self.x("keydown","c")
        try:self.drag(self.geo.point((p["x"],p["y"])),self.geo.point(dest),dur)
        finally:self.x("keyup","c")
        p["x"],p["y"]=dest

    def vector(self,index,angle,length,dur=1.6):
        p=self.pads[index];anchor=(p["hx"],p["hy"])
        self.drag(self.geo.handle(anchor,p["ha"],p["hm"]),self.geo.handle(anchor,angle,length),dur)
        p["ha"],p["hm"]=angle,length

    def plate(self):
        self.drag(self.controls["plate_low"],self.controls["plate_high"],2)

    def release(self):
        self.key("Escape");self.key("f")

    def perform(self):
        self.begin("02-encounters",ENCOUNTERS);self.hold(7);self.end_scene()
        self.begin("03-sources",SOURCES);self.hold(7);self.end_scene()
        self.begin("04-proximity",PROXIMITY);self.circle(0,(.49,.53));self.hold(4);self.circle(0,(.09,.86));self.hold(4);self.circle(0,(.39,.60));self.hold(3);self.end_scene()
        self.begin("05-space",SPACE);self.circle(1,(.74,.56));self.hold(3);self.circle(1,(.58,.33));self.hold(4);self.end_scene()
        self.begin("06-vectors",VECTORS);self.vector(2,2.1,65);self.hold(2);self.vector(3,-.55,55);self.hold(3);self.end_scene()
        self.begin("07-plate",PLATE);self.plate();self.hold(7);self.end_scene()
        self.begin("08-swerve",SWERVE);self.release();self.hold(14);self.end_scene()
        self.begin("09-edges",EDGES);self.key("space");self.hold(10);self.end_scene()
        self.begin("10-listen",LISTEN);self.hold(14);self.end_scene()
        self.begin("11-formats",FORMATS);self.hold(7);self.end_scene()
        self.begin("12-download",DOWNLOAD);self.hold(5);self.end_scene()


def self_test(folder):
    data=make_layout(folder/"clinamen.json")
    assert json.loads((folder/"clinamen.json").read_text())==data
    assert len(data["pads"])==6 and data["freeze"] and data["bounce"] and data["samples"]==[]
    assert {p["source"] for p in data["pads"]}=={"lines","breath","spectral","klang"}
    for w,h in ((1288,1014),(1288,854),(1260,750)):
        g=Geometry(250,10,w,h);g.validate()
        for x,y in g.controls().values():
            assert g.ax+g.aw<=x<g.ex+g.ew and g.ay<=y<g.ay+g.ah
        for p in data["pads"]:
            for x,y in (g.point((p["x"],p["y"])),g.handle((p["hx"],p["hy"]),p["ha"],p["hm"])):
                assert g.ax<x<g.ax+g.aw and g.ay<y<g.ay+g.ah
        # Every starting circle has a neighbour inside the real Reach distance.
        for p in data["pads"]:
            assert min(math.hypot((p["x"]-q["x"])*600*g.aw/g.ah,(p["y"]-q["y"])*600)
                       for q in data["pads"] if q is not p)<data["settings"]["reach"]
