"""GrainBox v0.1.0: native two-space granular performance; native rehearsal pending."""
import json
from engine.captions import INTRO, FORMATS, DOWNLOAD
from ._native import PanelGeometry, NativeRecorder, make_library, sample_refs, check_samples

C02="GrainBox is a granular instrument with two independent sound spaces."
C03="Each grain reads a tiny fragment of a sound. The blue box selects its position."
C04="The orange box controls grain duration and grains per second."
C05="The red box changes playback speed and can reverse the grains."
C06="Random variation of grain duration, rate and position creates an evolving texture."
C07="The yellow box sets stereo spread and amplitude."
C08="Each space has its own reverb, with adjustable delays and decay."
C09="Switch on the second space and layer a different granular texture."
C10="Restrict grains to a region or use a pitch grid to shape their pitches."
C11="Both spaces play together, with independent controls and reverb."
C12="Resample both spaces, then granulate the resulting sound again."
C13="Save both spaces in a session and record the performance to stereo WAV."
TRANSLATIONS={
    INTRO:["ixi audio es un proyecto de software musical experimental e investigación artística.","ixi audio er verkefni á sviði tilraunakennds tónlistarhugbúnaðar og listrænna rannsókna.","ixi audio musika-software esperimentala eta ikerketa artistikoa uztartzen dituen proiektua da."],
    C02:["GrainBox es un instrumento granular con dos espacios sonoros independientes.","GrainBox er kornahljóðfæri með tveimur sjálfstæðum hljóðsvæðum.","GrainBox bi soinu-eremu independenteko tresna granularra da."],
    C03:["Cada grano lee un pequeño fragmento del sonido. La caja azul selecciona su posición.","Hvert korn les lítið brot úr hljóði. Blái reiturinn velur staðsetningu þess.","Grano bakoitzak soinuaren zati txiki bat irakurtzen du. Kutxa urdinak haren posizioa hautatzen du."],
    C04:["La caja naranja controla la duración y cantidad de granos por segundo.","Appelsínuguli reiturinn stýrir lengd korna og fjölda þeirra á sekúndu.","Kutxa laranjak granoen iraupena eta segundoko grano kopurua kontrolatzen ditu."],
    C05:["La caja roja cambia la velocidad de reproducción y puede invertir los granos.","Rauði reiturinn breytir spilunarhraða og getur spilað kornin aftur á bak.","Kutxa gorriak erreprodukzio-abiadura aldatzen du eta granoak alderantzika ditzake."],
    C06:["La variación aleatoria de duración, velocidad y posición crea una textura cambiante.","Tilviljanakennd breyting á lengd, hraða og staðsetningu korna skapar síbreytilega áferð.","Granoen iraupenaren, abiaduraren eta posizioaren ausazko aldaketek ehundura aldakorra sortzen dute."],
    C07:["La caja amarilla controla la amplitud estéreo y el nivel sonoro.","Guli reiturinn stýrir víðómsbreidd og hljóðstyrk.","Kutxa horiak estereo-zabalera eta soinu-maila kontrolatzen ditu."],
    C08:["Cada espacio tiene su propia reverberación, con retardos y decaimiento ajustables.","Hvort svæði hefur sinn bergmálshljóm með stillanlegum töfum og deyfingu.","Eremu bakoitzak bere erreberberazioa du, atzerapen eta desintegrazio doigarriekin."],
    C09:["Activa el segundo espacio y superpón una textura granular diferente.","Kveiktu á seinna svæðinu og leggðu aðra kornáferð yfir.","Aktibatu bigarren eremua eta gainjarri beste ehundura granular bat."],
    C10:["Limita los granos a una región o utiliza una rejilla tonal para definir sus alturas.","Takmarkaðu korn við svæði eða notaðu tónhæðarnet til að móta tónhæð þeirra.","Mugatu granoak eremu batera edo erabili tonu-altueraren sareta haien altuerak moldatzeko."],
    C11:["Los dos espacios suenan conjuntamente, con controles y reverberación independientes.","Bæði svæðin spila saman með sjálfstæðum stýringum og bergmálshljómi.","Bi eremuek batera jotzen dute, kontrol eta erreberberazio independenteekin."],
    C12:["Remuestrea los dos espacios y vuelve a granularizar el sonido resultante.","Endursamplaðu bæði svæðin og kornavinnðu hljóðið sem verður til aftur.","Berriz lagindu bi eremuak eta bihurtu sortutako soinua berriro grano."],
    C13:["Guarda los dos espacios en una sesión y graba la interpretación en WAV estéreo.","Vistaðu bæði svæðin í vinnulotu og taktu flutninginn upp í steríó WAV.","Gorde bi eremuak saio batean eta grabatu emanaldia WAV estereo formatuan."],
    FORMATS:["Disponible en versión autónoma, VST3, LV2 y AU (macOS).","Fæst sem sjálfstætt forrit og sem VST3-, LV2- og AU-viðbætur (AU á macOS).","Aplikazio autonomo gisa eta VST3, LV2 eta AU (macOS) plugin gisa eskuragarri."],
    DOWNLOAD:["Descárgalo en www.ixi-audio.net.","Sæktu forritið á www.ixi-audio.net.","Deskargatu www.ixi-audio.net webgunean."],
}

TITLE='GrainBox — Two Granular Sound Spaces | ixi audio demo'
DESCRIPTION=('GrainBox is a granular instrument by ixi audio. Transform two sounds into independent clouds of grains, explore duration, density, rate, randomness, stereo spread and reverb, then resample the mixture and granulate it again. A native recreation of an ixi audio instrument first made in 2004 in SuperCollider. Available as Standalone, VST3, LV2 and AU (macOS).\n\nDownload: https://github.com/enrike/GrainBox/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')

# Names, order and axes match the v0.1.0 Model.h kBoxes array. Coordinates
# are normalized, y bottom to top. Unused axes are still saved in sessions.
NAMES=('Orange','Pale orange','Red','Pale red','Blue','Pale blue','Yellow','Green','Violet','Teal')
START_A=[(.58,.55),(.10,.80),(.34,.75),(.12,.56),(.38,.28),(.10,.34),(.68,.40),(.82,.14),(.39,.13),(.58,.12)]
START_B=[(.58,.43),(.12,.76),(.34,.75),(.11,.54),(.38,.28),(.10,.33),(.68,.30),(.82,.14),(.39,.13),(.58,.12)]

def setup_samples(folder):
    paths=make_library(folder,[('Moving pitched spectrum','granular-tone',10.0),('Uneven metallic fragments','granular-metal',10.0)])
    spaces=[]
    for i,coords in enumerate((START_A,START_B)):
        spaces.append({'name':'AB'[i],'sample':i,'on':i==0,'clip':{'start':0,'end':1},
                       'boxes':[{'name':name,'x':x,'y':y} for name,(x,y) in zip(NAMES,coords)],
                       'backgroundColor':'#ffffff','pitchGrid':'off'})
    state={'app':'GrainBox','version':1,'samples':sample_refs(paths),'activeSample':0,'spaces':spaces,
           'activeSpace':'A','guides':True,'grainMarks':True,'masterVol':-9}
    layout=folder/'Demo layout.json';layout.write_text(json.dumps(state,indent=2))
    return layout,paths

class Geometry(PanelGeometry):
    panel_height=534
    def point(self,space,p):
        w0=(self.aw-1)//2;w=w0 if space==0 else self.aw-w0-1
        left=self.ax if space==0 else self.ax+w0+1
        # Native halfBounds.reduced(BOX_PX / 2), BOX_PX=14.
        return round(left+7+p[0]*(w-14)),round(self.ay+7+(1-p[1])*(self.ah-14))
    def controls(self):
        L,R=self.left,self.right;P=self.panel
        # InspectorContent::resized, RegionSection::kHeight=62, SessionRow::idealHeight=46.
        return {'load':P(L+58,110),'space_a':P(L+69,46),'space_b':P(L+107,46),
                'region_end':P(R-3,167),'region_start':P(L+3,167),'grid':P(L+75,235),
                'source':P(R-20,299),'threshold_off':P(L+60,326),'record':P((L+R)/2,355),
                'import':P(R-25,421),'save':P(R-76,421),**self.top_controls(118)}

class GrainBoxRecorder(NativeRecorder):
    app_name='GrainBox';version='v0.1.0';geometry_class=Geometry
    min_height=790;thumbnail_caption=C11;title=TITLE;description=DESCRIPTION;translations=TRANSLATIONS
    def prepare_files(self):
        self.layout,self.samples=setup_samples(self.work/'samples')
        self.positions=[list(START_A),list(START_B)]

    def box(self,space,index,end,dur=2.1):
        a=self.positions[space][index]
        self.drag(self.geo.point(space,a),self.geo.point(space,end),dur)
        self.positions[space][index]=end

    def proof(self,state,resampled):
        spaces=state.get('spaces',[]);names=self.names(state)
        if len(spaces)!=2 or not all(s.get('on') for s in spaces):raise RuntimeError('Expected both native spaces on.')
        if any(len(s.get('boxes',[]))!=10 for s in spaces):raise RuntimeError('Expected ten boxes in each space.')
        a,b=spaces
        if not 0<=a.get('sample',-1)<len(names) or names[a['sample']]!=self.samples[0].name:
            raise RuntimeError('Space A lost its original sample.')
        if not 0<=b.get('sample',-1)<len(names) or names[b['sample']]!=resampled.name:
            raise RuntimeError('Space B did not receive resampled output.')
        if a.get('pitchGrid')!='harmonic':raise RuntimeError('Space A harmonic pitch grid did not take effect.')
        for s,indexes in ((0,(0,1,2,3,4,5,6,7,8,9)),(1,(0,4))):
            for i in indexes:
                box=next((v for v in spaces[s]['boxes'] if v.get('name')==NAMES[i]),None)
                if box is None:raise RuntimeError('Missing native control box '+NAMES[i])
                x,y=self.positions[s][i]
                # Rate y may be quantized after enabling the harmonic grid.
                if abs(box['x']-x)>.10 or (i!=2 and abs(box['y']-y)>.10):
                    raise RuntimeError(f'Space {s+1}, {NAMES[i]} did not move to expected position.')

    def perform(self):
        self.begin('02-title',C02);self.hold(7);self.end_scene()
        self.begin('03-position',C03);self.box(0,4,(.74,.28),3);self.hold(2);self.box(0,4,(.61,.28),2.3);self.hold(3);self.end_scene()
        self.begin('04-density',C04);self.box(0,0,(.72,.38));self.hold(3)
        self.box(0,0,(.40,.86),3.0);self.hold(5);self.end_scene()
        self.begin('05-rate',C05);self.box(0,2,(.34,.63));self.hold(3);self.box(0,2,(.34,.30),2.6);self.hold(4);self.end_scene()
        self.begin('06-random',C06);self.box(0,1,(.22,.81));self.hold(1.5);self.box(0,3,(.22,.59));self.hold(1.5);self.box(0,5,(.20,.38));self.hold(4);self.end_scene()
        self.begin('07-stereo',C07);self.box(0,6,(.86,.45),3);self.hold(6);self.end_scene()
        self.begin('08-reverb',C08);self.box(0,7,(.82,.29));self.hold(3);self.box(0,8,(.44,.19));self.hold(1.5);self.box(0,9,(.60,.19));self.hold(4);self.end_scene()
        self.begin('09-second-space',C09);self.click(self.geo.point(1,(.94,.92)),3);self.ctrl('space_b')
        self.box(1,0,(.45,.64));self.hold(6);self.end_scene()
        self.begin('10-region-grid',C10);self.drag(self.controls['region_end'],(round(self.geo.left+.76*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2)
        self.box(1,4,(.72,.28));self.hold(2);self.ctrl('space_a');self.select_combo('grid',3,4);self.hold(3);self.end_scene()
        self.begin('11-two-spaces',C11);self.box(0,0,(.45,.82));self.hold(3);self.ctrl('space_b');self.box(1,0,(.50,.72));self.hold(8);self.end_scene()
        self.begin('12-resample',C12);self.ctrl('space_b');resampled=self.record_resample(7)
        self.box(1,4,(.53,.28));self.box(1,0,(.36,.63));self.hold(3);self.end_scene()
        self.begin('13-session',C13);state=self.save_native();self.proof(state,resampled);self.record_wav();self.end_scene()
        self.begin('14-formats',FORMATS);self.hold(5);self.end_scene()
        self.begin('15-download',DOWNLOAD);self.hold(5);self.end_scene();self.cues[-1][1]=self.elapsed()

def self_test(folder):
    layout,paths=setup_samples(folder);check_samples(paths)
    state=json.loads(layout.read_text())
    assert len(state['spaces'])==2 and state['spaces'][0]['on'] and not state['spaces'][1]['on']
    assert all(len(s['boxes'])==10 and [b['name'] for b in s['boxes']]==list(NAMES) for s in state['spaces'])
    g=Geometry(259,95,1288,854);g.validate()
    assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    for i,points in enumerate((START_A,START_B)):
        assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in [g.point(i,p) for p in points])
