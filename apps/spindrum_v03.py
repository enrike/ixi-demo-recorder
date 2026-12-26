"""SpinDrum 0.3.0 source-calibrated demo; real JUCE/JACK capture.
Native rehearsal required. The v0.2 profile remains available separately.
"""
import json
from apps._native import FoldingCards, NativeRecorder, new_native_session
from engine.util import sleep, wait_for
from engine.captions import INTRO, FORMATS, DOWNLOAD, FORMAT_TRANSLATIONS, FORMAT_DESCRIPTION
from apps.spindrum import (SpinDrumRecorder as LegacyRecorder, Geometry as LegacyGeometry,
                           setup_samples, self_test as test_samples, TRANSLATIONS as LEGACY_TRANSLATIONS,
                           A, B, C, D, A_MOVED, B_MOVED)

CLASSIC = "SpinDrum is a rhythm instrument first created by ixi audio in 2003."
PITCH_GRID = "Shape pitched rhythms with the Pitch Grid: scales and harmonic series give the field different tunings."
CREATE = "Each square triggers a sound at the top. Add five hits in three beats against three hits in four."
SEVEN = "A seven-hit spin over five beats adds another rhythmic cycle."
SPACE = "Left and right set stereo pan; bottom and top change pitch. Spin size represents volume."
TURN = "All spins share a tempo, but each has its own turn length. Their cycles intersect in new ways."
PHASE = "Hold a spin to shift its phase. Restart places the selected spin back on the next beat."
REGION = "Change a sample’s region and reverse its playback without changing the rhythm."
LISTEN = "The result is a shifting rhythm, not a fixed sequence of repeated bars."
RESAMPLE = "Sample the actual output of SpinDrum. Gain controls the level of the new recording."
FOUR = "Feed that recording into a four-hit spin with a seven-beat turn. A rhythm becomes another sound."
FIELD = "Play the field as an instrument, or let its rhythms evolve on their own."
TRANSLATIONS = {
    INTRO: LEGACY_TRANSLATIONS[INTRO],
    FORMATS: FORMAT_TRANSLATIONS,
    DOWNLOAD: LEGACY_TRANSLATIONS[DOWNLOAD],
    CLASSIC: ["SpinDrum es un instrumento rítmico creado originalmente por ixi audio en 2003.","SpinDrum er rytmahljóðfæri sem ixi audio skapaði fyrst árið 2003.","SpinDrum ixi audio-k 2003an sortutako erritmo-tresna da."],
    PITCH_GRID: ["Moldea los ritmos afinados con Pitch Grid: las escalas y las series armónicas dan al campo distintas afinaciones.","Mótaðu takt með tónhæðum með Pitch Grid: tónstigar og yfirtónaraðir gefa sviðinu mismunandi stillingar.","Moldatu tonu-altueradun erritmoak Pitch Grid-ekin: eskalek eta serie harmonikoek afinazio desberdinak ematen dizkiote eremuari."],
    CREATE: ["Cada cuadrado dispara un sonido arriba. Añade cinco golpes en tres pulsos frente a tres golpes en cuatro.","Hver ferningur kveikir á hljóði efst í hringnum. Bættu fimm slögum á þremur sláttum við þrjú á fjórum.","Karratu bakoitzak soinua abiarazten du goiko puntuan. Gehitu bost kolpe hiru pultsutan, lau pultsuko hiru kolpeen aurka."],
    SEVEN: ["Un giro de siete golpes en cinco pulsos añade otro ciclo rítmico.","Hringur með sjö slögum á fimm sláttum bætir við annarri takthringrás.","Bost pultsuko zazpi kolpeko biraketak beste erritmo-ziklo bat gehitzen du."],
    SPACE: ["Izquierda y derecha controlan el panorama estéreo; abajo y arriba cambian la altura. El tamaño del giro representa el volumen.","Vinstri og hægri stýra víðómi; neðri og efri staða breyta tónhæð. Stærð hringsins sýnir hljóðstyrk.","Ezker-eskuin estereo-panorama kontrolatzen da; behe-goian tonu-altuera aldatzen da. Biraketaren tamainak bolumena adierazten du."],
    TURN: ["Todos los giros comparten tempo, pero cada uno tiene su propia duración. Sus ciclos se cruzan de nuevas maneras.","Allir hringir deila hraða, en hver hefur sína eigin snúningslengd. Hringrásirnar mætast á nýjan hátt.","Biraketa guztiek tempoa partekatzen dute, baina bakoitzak bere iraupena du. Zikloak modu berrietan gurutzatzen dira."],
    PHASE: ["Retén un giro para desfasarlo. Restart coloca el giro seleccionado de nuevo en el siguiente pulso.","Haltu hring til að hliðra fasa hans. Restart setur valinn hring af stað á næsta slætti.","Eutsi biraketa bati fasea desplazatzeko. Restart-ek hautatutako biraketa hurrengo pultsuan abiarazten du berriz."],
    REGION: ["Cambia la región de una muestra e invierte su reproducción sin cambiar el ritmo.","Breyttu spilunarsvæði hljóðsýnis og snúðu því við án þess að breyta taktinum.","Aldatu laginaren erreprodukzio-eremua eta alderantzikatu erritmoa aldatu gabe."],
    LISTEN: ["El resultado es un ritmo cambiante, no una secuencia fija de compases repetidos.","Útkoman er síbreytilegur taktur, ekki föst röð endurtekinna takta.","Emaitza erritmo aldakorra da, ez errepikatutako konpasen sekuentzia finko bat."],
    RESAMPLE: ["Remuestrea la salida real de SpinDrum. Gain controla el nivel de la nueva grabación.","Endursamplaðu raunverulegt úttak SpinDrum. Gain stýrir hljóðstyrk nýju upptökunnar.","Berriz lagindu SpinDrum-en benetako irteera. Gain-ek grabazio berriaren maila kontrolatzen du."],
    FOUR: ["Introduce la grabación en un giro de cuatro golpes y siete pulsos. Un ritmo se convierte en otro sonido.","Settu upptökuna í hring með fjórum slögum á sjö sláttum. Taktur verður að öðru hljóði.","Sartu grabazioa lau kolpeko eta zazpi pultsuko biraketa batean. Erritmo bat beste soinu bihurtzen da."],
    FIELD: ["Toca el campo como un instrumento o deja que sus ritmos evolucionen por sí mismos.","Spilaðu á sviðið eins og hljóðfæri eða leyfðu taktinum að þróast sjálfum.","Jo eremua tresna bat bezala edo utzi erritmoei beren kabuz eboluzionatzen."],
}

TITLE = 'SpinDrum — Rotating Polyrhythms, Phase and Resampling | ixi audio demo'
DESCRIPTION = ('SpinDrum is an experimental rhythm instrument created by ixi audio in 2003. '
               'Discover independent rotating patterns, pitch grids and harmonic scales, stereo space, '
               'phase shifts, sample editing and output resampling. ' + FORMAT_DESCRIPTION +
               '\n\nDownload: https://github.com/enrike/SpinDrum/releases\nMore about ixi audio: https://www.ixi-audio.net/\n')

class Geometry(LegacyGeometry):
    def __init__(self,x,y,w,h):
        super().__init__(x,y,w,h)
        self.open = {'sampling':False,'sessions':False,'settings':True}

    def controls(self):
        # InspectorContent::resized, FoldHead and SessionRow in SpinDrum 0.3.0.
        sampling=550
        sessions=sampling+(135 if self.open['sampling'] else 30)+6
        settings=sessions+(82 if self.open['sessions'] else 30)+6
        total=settings+(206 if self.open['settings'] else 30)+6
        self.right=self.ex+self.ew-18-(8 if self.ah<total else 0)
        L,R=self.left,self.right
        P=lambda x,y:(round(x),round(self.ay+y))
        c={'turn':P(R-97,107),'load':P(L+58,280),
           'reverse_on':P(R-18,306),'reverse_off':P(R-57,306),
           'region_end':P(R-3,363),'region_center':P((L+R)/2,363),
           'sampling':P(L+45,sampling+14),'sessions':P(L+45,sessions+14),
           'settings':P(L+45,settings+14),
           'rec_wav':(self.ex+self.ew-14-40-40-60-64,self.ey+22),
           'panel':(self.ex+self.ew-14-40-16,self.ey+22)}
        if self.open['sampling']:
            c.update(source=P(R-24,sampling+39),record=P((L+R)/2,sampling+114),
                     threshold=P(L+60,sampling+86))
        if self.open['sessions']:
            c.update(session=P(L+100,sessions+39),save=P(R-76,sessions+39),
                     import_session=P(R-25,sessions+39))
        if self.open['settings']:
            c.update(grid=P(L+90,settings+92),scale=P((L+142+R)/2,settings+92))
        return c

class SpinDrumRecorder(FoldingCards,LegacyRecorder):
    version='v0.3.0'
    geometry_class=Geometry
    min_height=960
    title=TITLE
    description=DESCRIPTION
    translations=TRANSLATIONS

    def prepare_files(self):
        self.layout,self.sounds=setup_samples(self.work/'samples')
        state=json.loads(self.layout.read_text())
        state['samples']=[{'path':str(self.sounds['bass']),'name':self.sounds['bass'].name}]
        state['current']['sample']=0
        state['spins']=[dict(state['current'],x=A[0],y=A[1],phase=.98,offset=0)]
        state['selected']=[]
        self.layout.write_text(json.dumps(state,indent=2))

    def prepare_app(self):
        self.card('settings',False)
        self.card('sessions',True)
        self.ctrl('import_session');self.choose(self.layout);sleep(2.5)
        self.card('sessions',False)
        self.snapshot('00-loaded-layout')

    def perform(self):
        self.begin('02-classic',CLASSIC);self.hold(9);self.end_scene()
        self.begin('03-create',CREATE);self.load_sound('metal');self.create(5,B);self.turn(3);self.hold(7);self.end_scene()
        self.begin('04-seven',SEVEN);self.load_sound('crackle');self.create(7,C);self.turn(5);self.hold(8);self.end_scene()
        self.begin('05-space',SPACE);self.select(A);self.drag(self.geo.point(A),self.geo.point(A_MOVED));self.hold(4)
        self.select(B);self.drag(self.geo.point(B),self.geo.point(B_MOVED));self.hold(5);self.end_scene()
        self.begin('06-turn',TURN);self.select(B_MOVED);self.turn(6);self.hold(10);self.end_scene()
        self.begin('07-phase',PHASE);self.hold_spin(C,.91);self.hold(3);self.hold_spin(A_MOVED,1.37)
        self.hold(4);self.select(C);self.key('q');self.hold(4);self.end_scene()
        self.begin('08-pitch-grid',PITCH_GRID);self.card('settings',True)
        self.select_combo('grid',3,4);self.hold(5)
        self.select_combo('grid',2,4);self.select_combo('scale',12,16);self.hold(6)
        self.select_combo('grid',0,4);self.card('settings',False);self.end_scene()
        self.begin('09-region',REGION);self.select(C)
        self.drag(self.controls['region_end'],(round(self.geo.left+.74*(self.geo.right-self.geo.left)),self.controls['region_end'][1]),2)
        self.ctrl('reverse_on');self.hold(8);self.end_scene()
        self.begin('10-listen',LISTEN);self.deselect();self.hold(20);self.end_scene()
        self.begin('11-resample',RESAMPLE);self.card('settings',False);self.card('sampling',True)
        self.select_combo('source',3,5);self.click(self.controls['threshold']);self.hold(3)
        self.ctrl('record');self.hold(6);self.ctrl('record');self.hold(3);self.end_scene()
        resampled=wait_for(lambda:sorted(self.home.rglob('rec-*.wav')),'native output resample',15)
        self.verify_sample_audio(resampled[-1])
        self.begin('12-four',FOUR);self.card('sampling',False);self.create(4,D);self.turn(7)
        self.select(D);self.ctrl('reverse_off')
        self.x('mousemove',*self.controls['region_center'],'click','--repeat',2,1)
        for _ in range(10):self.key('w')
        self.hold(11);self.end_scene()
        self.begin('13-field',FIELD);self.deselect();self.ctrl('panel');self.hold(15);self.end_scene()
        self.begin('14-formats',FORMATS);self.hold(7);self.end_scene()
        self.begin('15-download',DOWNLOAD);self.hold(7);self.end_scene()
        # End recording before opening any native save dialog. A session proof
        # is diagnostic only and never blocks the normal audio/video render.
        self.close_capture()
        self.post_capture_check(lambda:self.check_saved(NativeRecorder.save_native(self)),lambda:self.ctrl('panel'))

    def check_saved(self,state):
        by_shape={s['squares']:s for s in state['spins']}
        if len(state['spins'])!=4 or set(by_shape)!={3,4,5,7}:raise RuntimeError('Expected four distinct spins: 3, 5, 7 and 4 hits.')
        for shape,beats in [(3,4),(5,6),(7,5),(4,7)]:
            if abs(by_shape[shape]['turnBeats']-beats)>.01:raise RuntimeError(f'Spin {shape}: expected {beats} beats per turn.')
        if not by_shape[7].get('reverse') or by_shape[7].get('regionEnd',1)>.96:raise RuntimeError('Reverse or region edit did not take effect.')
        assert all('phase' in s and 'offset' in s for s in state['spins']), 'Missing saved spin phases'
        names=NativeRecorder.names(state)
        for shape,kind in [(3,'bass'),(5,'metal'),(7,'crackle')]:
            idx=by_shape[shape]['sample']
            assert 0<=idx<len(names) and names[idx]==self.sounds[kind].name, f'Wrong sound on spin {shape}'
        idx=by_shape[4]['sample']
        assert 0<=idx<len(names) and names[idx].startswith('rec-'), 'Fourth spin did not receive resampled output'
        assert not by_shape[4]['reverse'] and by_shape[4]['regionEnd']>.99, 'Resampled spin region not restored'
        assert abs(by_shape[3]['x']-A_MOVED[0])+abs(by_shape[3]['y']-A_MOVED[1])<=.10,'First spin did not move to expected location'

def self_test(folder):
    test_samples(folder)
    g=Geometry(259,26,1288,1024)
    for sampling,sessions,settings in [(False,False,True),(False,True,False),(True,False,False),(False,False,False)]:
        g.open=dict(sampling=sampling,sessions=sessions,settings=settings)
        assert all(g.x<=x<g.x+g.w and g.y<=y<g.y+g.h for x,y in g.controls().values())
    assert len(TRANSLATIONS)==15 and all(len(v)==3 and all(v) for v in TRANSLATIONS.values())
    # Session export can use the native timestamped filename. A portal timeout
    # after capture is diagnostic, not a render failure.
    import contextlib, io
    proof=folder/'session-regression';proof.mkdir()
    suggested=proof/'spindrum-native-timestamp.json'
    suggested.write_text(json.dumps({'app':'SpinDrum','savedAt':'test','spins':[],'samples':[]}))
    assert new_native_session(proof,{},'SpinDrum')[0]==suggested
    class Mock(FoldingCards):
        diagnostic=proof
        def card(self,*args):pass
    def failure():raise RuntimeError('Timed out: native session file')
    with contextlib.redirect_stdout(io.StringIO()):
        Mock().post_capture_check(failure,lambda:None)
    assert 'Timed out' in (proof/'session-proof-warning.txt').read_text()
