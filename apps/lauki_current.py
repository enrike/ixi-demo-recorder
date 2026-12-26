"""Lauki current main (post-v0.3.2, SP-303-style pad modes).
Native performance, not an exhaustive interface walkthrough.
"""
import json
from engine.util import sleep, wait_for
from engine.captions import INTRO, FORMATS, DOWNLOAD, FORMAT_DESCRIPTION
from .lauki import LaukiRecorder as LegacyRecorder, Geometry as OldGeometry, PTS, TRANSLATIONS as OLD_TRANSLATIONS, self_test as test_old
from ._native import FoldingCards, NativeRecorder, new_native_session

TITLE='Lauki — A Spatial Sampler in Performance | ixi audio demo'
DESCRIPTION=('Lauki by ixi audio is a spatial sampler. Play independent sounds on a two-dimensional field, '
             'move loops through space and pitch, let unequal gaps and small tuning variations create changing patterns, '
             'play momentary sounds and feed the result back into the field. '+FORMAT_DESCRIPTION+
             '\n\nDownload: https://github.com/enrike/Lauki/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')

LAYERS="Each pad holds a sound. Start independent loops to build an evolving composition."
SPACE="Move a sounding pad through stereo space and pitch, without interrupting its loop."
GAP="Add silence between repetitions. Independent loops no longer fall into the same pattern."
DETUNE="Small random changes of pitch at each repetition make a loop less predictable."
GATE="A pad can play once, or sound only while held: small gestures become part of the composition."
GRID="A musical scale shapes the pitches of the moving loops."
RESAMPLE="Capture the sound of the whole field and bring that recording back as another playable pad."
LISTEN="Independent sounds and gestures have become an evolving spatial composition."
TRANSLATIONS=dict(OLD_TRANSLATIONS)
TRANSLATIONS.update({
 LAYERS:["Cada pad contiene un sonido. Inicia bucles independientes para construir una composición cambiante.","Hver hljóðreitur geymir hljóð. Settu sjálfstæðar lykkjur af stað og byggðu upp tónverk sem þróast.","Pad bakoitzak soinu bat du. Abiarazi begizta independenteak, etengabe garatzen den konposizio bat sortzeko."],
 SPACE:["Desplaza un pad que está sonando por el espacio estéreo y la altura tonal, sin interrumpir su bucle.","Færðu hljóðreit sem er að spila um steríórýmið og tónhæðina án þess að rjúfa lykkjuna.","Mugitu jotzen ari den pad bat estereo-espazioan eta tonu-altueran zehar, begizta eten gabe."],
 GAP:["Añade silencio entre repeticiones. Los bucles independientes dejan de coincidir en el mismo patrón.","Bættu þögn á milli endurtekninga. Sjálfstæðar lykkjur falla ekki lengur í sama mynstur.","Gehitu isiluneak errepikapenen artean. Begizta independenteek ez dute patroi berean bat egiten."],
 DETUNE:["Pequeñas variaciones aleatorias de afinación en cada repetición hacen que un bucle sea menos predecible.","Litlar tilviljanakenndar tónhæðarbreytingar við hverja endurtekningu gera lykkjuna ófyrirsjáanlegri.","Errepikapen bakoitzeko afinazio-aldaketa ausazko txikiek begizta ezustekoagoa egiten dute."],
 GATE:["Un pad puede sonar una vez o solo mientras se mantiene pulsado: los pequeños gestos forman parte de la composición.","Hljóðreitur getur hljómað einu sinni eða aðeins meðan honum er haldið niðri: smáar hreyfingar verða hluti af tónverkinu.","Pad batek behin jo dezake, edo sakatuta dagoen bitartean soilik: keinu txikiak konposizioaren parte bihurtzen dira."],
 GRID:["Una escala musical define las alturas tonales de los bucles en movimiento.","Tónstigi mótar tónhæðir lykkjanna á hreyfingu.","Musika-eskala batek mugitzen ari diren begizten tonu-altuerak moldatzen ditu."],
 RESAMPLE:["Captura el sonido de todo el campo y reincorpora esa grabación como otro pad que puedes tocar.","Taktu upp hljóðið af öllu sviðinu og settu upptökuna aftur inn sem nýjan spilanlegan hljóðreit.","Grabatu eremu osoaren soinua eta sartu grabazio hori berriz, jo daitekeen beste pad gisa."],
 LISTEN:["Los sonidos y gestos independientes se han convertido en una composición espacial cambiante.","Sjálfstæð hljóð og hreyfingar eru orðin að síbreytilegu rýmistónverki.","Soinu eta keinu independenteak etengabe garatzen den konposizio espazial bihurtu dira."],
})

class Geometry(OldGeometry):
    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open={'sampling':False,'sessions':False,'settings':True}

    def controls(self):
        # InspectorContent::resized at current main; the Pad and Pad Control cards do not fold.
        sampling=404
        sessions=sampling+(165 if self.open['sampling'] else 26)+6
        settings=sessions+(80 if self.open['sessions'] else 26)+6
        total=settings+(247 if self.open['settings'] else 26)+6
        self.right=self.ex+self.ew-18-(8 if self.ah<total else 0)
        L,R=self.left,self.right;P=self.panel
        top=self.ex+self.ew-14
        c={'sample':P(R-20,47),'region_end':P(R-3,133),
           'gate':P(L+(R-L)/6,214),'loop':P((L+R)/2,214),'reverse':P(R-(R-L)/6,214),
           'gap_start':P(L+48,239),'gap_end':P(R-68,239),
           'detune_start':P(L+48,260),'detune_end':P(R-68,260),
           'sampling':P(L+45,sampling+15),'sessions':P(L+45,sessions+15),'settings':P(L+45,settings+15),
           'panel':(top-40-16,self.ey+22)}
        if self.open['sampling']:
            c.update(source=P(R-25,sampling+39),threshold_off=P(L+55,sampling+86),
                     into_off=P(R-57,sampling+117),record=P((L+R)/2,sampling+144))
        if self.open['sessions']:
            c.update(import_session=P(R-25,sessions+39),save=P(R-76,sessions+39))
        if self.open['settings']:
            c.update(grid=P(L+75,settings+92),scale=P((L+140+R)/2,settings+92))
        return c

class LaukiRecorder(FoldingCards,LegacyRecorder):
    version='main (post-v0.3.2)'
    geometry_class=Geometry
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS
    thumbnail_caption=LISTEN

    def prepare_files(self):
        super().prepare_files()
        state=json.loads(self.layout.read_text())
        ref={'name':'Wood','path':str(self.wood.resolve()),'duration':2.0}
        state['samples'].append(ref)
        # Reuse the earlier recorder's three local fixtures. Prepare the library before recording,
        # without the built-in development/test sound or file dialogs appearing in the performance.
        for key,pad in zip(PTS,state['pads']):
            pad['volumeDb']=-7
            pad['gate']=False;pad['loopGap']=0;pad['detune']=0
            pad.pop('retrigger',None)
            if key in ('A','B'):
                pad.update(sample=ref,name='Wood')
            if key=='E':pad['loop']=False
            if key=='F':pad['volumeDb']=-14
        state['global']['masterVolumeDb']=-6
        self.layout.write_text(json.dumps(state,indent=2))

    def prepare_app(self):
        self.card('settings',False);self.card('sessions',True)
        self.ctrl('import_session');self.choose(self.layout);sleep(3)
        self.card('sessions',False);self.click_pad('A');sleep(2)
        self.snapshot('00-playing')

    def select_pad(self,name):
        # Shift-click adds a pad to the selection but does not play or stop it.
        self.click(self.geo.pad((.96,.94)))
        self.x('keydown','Shift_L')
        try:self.click_pad(name)
        finally:self.x('keyup','Shift_L')

    def move_pad(self,name,to):
        self.select_pad(name)
        self.x('keydown','Control_L')
        try:self.drag(self.pad(name),self.geo.pad(to))
        finally:self.x('keyup','Control_L')
        self.pos[name]=to

    def amount(self,control,fraction):
        a,b=self.controls[control+'_start'],self.controls[control+'_end']
        self.drag(a,(round(a[0]+(b[0]-a[0])*fraction),a[1]),1.2)

    def hold_pad(self,name,seconds):
        self.move(self.pad(name));self.x('mousedown',1)
        try:self.hold(seconds)
        finally:self.x('mouseup',1)
        sleep(.2)

    def perform(self):
        self.begin('02-title','Lauki — a spatial sampler by ixi audio.');self.hold(7);self.end_scene()
        self.begin('03-layers',LAYERS);self.click_pad('B');self.hold(3.2);self.click_pad('C');self.hold(4)
        self.click_pad('D');self.hold(6);self.end_scene()
        self.begin('04-space',SPACE);self.move_pad('A',(.53,0));self.hold(3)
        self.move_pad('A',(.53,.58));self.hold(3);self.move_pad('A',(-.34,.04));self.hold(4);self.end_scene()
        self.begin('05-gaps',GAP);self.select_pad('B');self.amount('gap',.62);self.hold(5)
        self.select_pad('C');self.amount('gap',.71);self.hold(9);self.end_scene()
        self.begin('06-detune',DETUNE);self.select_pad('C');self.amount('detune',.38);self.hold(6)
        self.select_pad('D');self.amount('detune',.55);self.hold(7);self.end_scene()
        self.begin('07-region','Change the sample region and reverse playback in real time.');self.select_pad('A')
        self.drag(self.controls['region_end'],(round(self.geo.left+.53*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2)
        self.hold(4);self.ctrl('reverse');self.hold(6);self.end_scene()
        self.begin('08-gate',GATE);self.click_pad('E');self.hold(3)
        self.select_pad('E');self.ctrl('gate')
        self.hold_pad('E',.65);self.hold(1.7);self.hold_pad('E',1.25);self.hold(2.2);self.hold_pad('E',.4);self.hold(4);self.end_scene()
        self.begin('09-scale',GRID);self.card('settings',True)
        self.select_combo('grid',2,4);self.select_combo('scale',12,16)
        self.move_pad('C',(.1,.45));self.hold(4);self.move_pad('D',(.28,-.35));self.hold(6);self.card('settings',False);self.end_scene()
        self.begin('10-resample',RESAMPLE);self.card('sampling',True)
        self.select_combo('source',3,5);self.ctrl('threshold_off');self.ctrl('into_off')
        self.ctrl('record');self.hold(6);self.ctrl('record');self.hold(3)
        resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),'native output resample',15)[-1]
        self.verify_sample_audio(resampled)
        self.card('sampling',False);self.click_pad('F');self.hold(8);self.end_scene()
        self.begin('11-listen',LISTEN);self.ctrl('panel');self.hold(20);self.end_scene()
        self.begin('12-formats',FORMATS);self.hold(7);self.end_scene()
        self.begin('13-download',DOWNLOAD);self.hold(6);self.end_scene()
        # A session chooser must never appear in the video or prevent it from rendering.
        self.close_capture()
        self.post_capture_check(lambda:self.check_saved(NativeRecorder.save_native(self),resampled),lambda:self.ctrl('panel'))

    def check_saved(self,state,resampled):
        pads=state.get('pads',[])
        if len(pads)!=len(PTS):raise RuntimeError('Unexpected pad count.')
        by_name=dict(zip(PTS,pads))
        if not by_name['A'].get('reverse') or by_name['A'].get('trimEnd',1)>.96:raise RuntimeError('Region or reverse did not take effect.')
        if by_name['B'].get('loopGap',0)<.1 or by_name['C'].get('loopGap',0)<.1:raise RuntimeError('Independent loop gaps were not applied.')
        if by_name['C'].get('detune',0)<.05 or by_name['D'].get('detune',0)<.05:raise RuntimeError('Detuning was not applied.')
        if not by_name['E'].get('gate') or by_name['E'].get('loop'):raise RuntimeError('Gate mode was not applied to the one-shot pad.')
        if state.get('global',{}).get('pitchGrid')!='scale':raise RuntimeError('Scale grid was not applied.')
        sample=by_name['F'].get('sample') or {}
        if not sample.get('name','').startswith('rec-'):raise RuntimeError('New recording was not assigned to pad F.')

def self_test(folder):
    test_old(folder)
    g=Geometry(259,31,1288,984)
    for card in ('settings','sessions','sampling'):
        g.open={k:k==card for k in g.open}
        assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert all(g.ax<=x<g.ax+g.aw and g.ay<=y<g.ay+g.ah for x,y in map(g.pad,PTS.values()))
    fixture=LaukiRecorder.__new__(LaukiRecorder);fixture.work=folder/'current-fixture';fixture.prepare_files()
    state=json.loads(fixture.layout.read_text());pads=dict(zip(PTS,state['pads']))
    assert len(state['samples'])==3 and pads['A']['sample']['name']==pads['B']['sample']['name']=='Wood'
    assert pads['E']['loop'] is False and pads['F']['volumeDb']<pads['A']['volumeDb']
    assert not any((p.get('sample') or {}).get('path','').startswith('builtin:') for p in pads.values())
    proof=folder/'session-regression';proof.mkdir()
    suggested=proof/'lauki-native-timestamp.json'
    suggested.write_text(json.dumps({'app':'Lauki','savedAt':'test','pads':[],'samples':[]}))
    assert new_native_session(proof,{},'Lauki')[0]==suggested
