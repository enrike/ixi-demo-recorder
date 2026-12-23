"""Record a separate calm, sparse FishTank soundtrack (not a public GUI demo)."""
from __future__ import annotations
import json, math, time
from pathlib import Path
from engine.audio import measure_loudness, write_report
from engine.captions import media_duration
from engine.util import output
from .fishtank import FishTankRecorder

DURATION=180
VISUAL={'num':16,'size':34,'movement':28,'gravity':48,'orbit':3,'rotation':1,'change':5}
AUDIO={'density':18,'eventRate':1,'encounterVoices':4,'decay':5,'harmonicity':18,'modes':6,'master':80}

def frequency_position(hz):
    return round(16000*math.log(hz/30)/math.log(8000/30))

class FishTankAmbientRecorder(FishTankRecorder):
    app_name='FishTank-ambient';version='online 3.0 — sparse audio'
    audio_only=True

    def start_capture(self):
        # The same sound engine as the real FishTank demo, at a deliberately
        # low event density. No hidden control panel is filmed or published.
        self.tap('#start');self.page.locator('#help').wait_for(state='hidden')
        settings={**VISUAL,**{'audio-'+k:v for k,v in AUDIO.items()},
                  'audio-low':frequency_position(65),'audio-high':frequency_position(1800)}
        actual={}
        for key,value in settings.items():
            current=self.page.locator('#'+key).evaluate("""(e,v)=>{
                e.value=String(v);
                e.dispatchEvent(new Event('input',{bubbles:true}));
                e.dispatchEvent(new Event('change',{bubbles:true}));
                return Number(e.value);
            }""",value)
            if abs(current-value)>.01:raise RuntimeError('FishTank did not apply sparse setting '+key)
            actual[key]=current
        self.colour('#dom','#416c9d');self.colour('#bg','#637b91')
        self.reveal()
        if self.page.locator('#audioEnable').get_attribute('aria-pressed')!='true':self.tap('#audioEnable')
        self.verify_audio_route()
        (self.diagnostic/'ambient-parameters.json').write_text(json.dumps(actual,indent=2))
        self.hold(8)
        self.wav_candidate=self.diagnostic/'unvalidated-ambient.wav'
        self.cap=self.proc('ffmpeg-capture','ffmpeg','-hide_banner','-y','-loglevel','warning',
                           '-f','pulse','-sample_rate','48000','-channels','2',
                           '-i',self.sink+'.monitor','-t',str(DURATION),
                           '-c:a','pcm_s16le',self.wav_candidate)
        print(f'Recording {DURATION} seconds of sparse real FishTank stereo sound...',flush=True)
        self.t0=time.monotonic()

    def perform(self):
        if self.cap.wait(timeout=DURATION+25)!=0:raise RuntimeError('FishTank ambient audio capture failed.')

    def finish(self):
        self.close_capture()
        if media_duration(self.wav_candidate)<DURATION-2:raise RuntimeError('Ambient soundtrack is incomplete.')
        meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',self.wav_candidate))
        audio=next(s for s in meta['streams'] if s['codec_type']=='audio')
        if audio['channels']!=2:raise RuntimeError('Expected real stereo FishTank audio.')
        measured=measure_loudness(self.wav_candidate)
        if not math.isfinite(measured['integrated_lufs']) or measured['integrated_lufs'] < -55:
            raise RuntimeError('Sparse FishTank recording is too quiet; no soundtrack approved.')
        if measured['true_peak_dbtp']>-.1:raise RuntimeError('Possible clipping in ambient recording.')
        write_report(self.diagnostic/'ambient-loudness.json',measured)
        self.wav_candidate.replace(self.folder/'FishTank-ambient.wav')
        print('Saved actual FishTank ambient soundtrack:',self.folder/'FishTank-ambient.wav',flush=True)

def self_test(folder):
    assert VISUAL['num']<=20 and VISUAL['movement']<=30
    assert AUDIO['eventRate']==1 and AUDIO['density']<20 and AUDIO['encounterVoices']==4
    assert frequency_position(65)<frequency_position(1800)<16000
