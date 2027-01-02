"""Local narration, shared by normal landscape recordings and previews."""
from array import array
import json
import math
import os
import shutil
import unicodedata
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import wave

from .captions import read_srt, media_duration
from .styletts import StyleTTS

RATE = 48000
VOICE_ROOT = Path.home()/'.local/share/ixi-demo-recorder'
DEFAULT_MODEL = VOICE_ROOT/'voices/en_GB-alba-medium.onnx'
DEFAULT_AHOTTS = VOICE_ROOT/'aHoTTS'


def ffmpeg(*args):
    return subprocess.check_output(['ffmpeg','-nostdin','-hide_banner','-v','error',*map(str,args)])


def probe(path):
    return json.loads(subprocess.check_output(
        ['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))


def speech_text(text, language='en'):
    text=' '.join(text.split())
    if language=='en':
        # The Basque digraph tx is pronounced like English ch. Use only a
        # spoken alias: the actual subtitles and metadata keep txalaparta.
        text=re.sub(r'\bwiresampler\b','wire sampler',text,flags=re.IGNORECASE)
        text=re.sub(r'\btxalaparta\b','chalaparta',text,flags=re.IGNORECASE)
        for old,new in (('Rec WAV','reck wave'),('WAV','wave'),('Enrike','En-dee-keh'),('OSC','O S C'),('VST3','V S T three'),('LV2','L V two'),('AU','A U'),
                        ('macOS','Mac O S'),('www.ixi-audio.net','ixi audio dot net')):
            text=re.sub(r'(?<!\w)'+re.escape(old)+r'(?!\w)',new,text)
    return text


def piper_synth(model):
    model=Path(model).expanduser().resolve()
    if not model.is_file() or not model.with_suffix('.onnx.json').is_file():
        raise ValueError(f'Piper voice or its .onnx.json config missing: {model}. See README setup.')
    try:
        try:from piper_tts import PiperVoice
        except ImportError:from piper import PiperVoice
    except ImportError as exc:
        raise ValueError('Install Piper with python -m pip install piper-tts in your virtual environment.') from exc
    voice=PiperVoice.load(str(model))
    def synth(text,path):
        with wave.open(str(path),'wb') as out:
            voice.synthesize_wav(text,out)
    return synth


def aholab_synth(root, voice='maider'):
    """Direct, shell-free invocation of the official HiTZ/Aholab VITS engine."""
    root=Path(root).expanduser().resolve()
    if voice not in ('maider','antton'):raise ValueError('Choose maider or antton for Aholab.')
    binary=root/'ahotts/tts';model=root/'ahotts/voices/eu'/voice
    dictionary=root/'ahotts/dicts/eu/eu_dicc'
    if not binary.is_file() or not (model/'vits.onnx').is_file():
        raise ValueError(f'Aholab {voice} not installed at {root}. Run ./setup-voices.sh --basque-only.')
    env=os.environ.copy()
    env['LD_LIBRARY_PATH']=str(root)+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    def synth(text,path):
        text=unicodedata.normalize('NFKC',text).translate(str.maketrans({
            '’':"'",'‘':"'",'“':'"','”':'"','–':'-','—':'-','…':'...','→':' '}))
        data=(text+'\n').encode('iso-8859-1',errors='replace')
        subprocess.run([str(binary),'-Lang=eu','-Method=Vits',f'-HDic={dictionary}',
                        f'-voice_path={model}',str(Path(path).resolve())],
                       input=data,cwd=root,env=env,check=True)
        if not Path(path).is_file():raise RuntimeError('Aholab did not produce the requested WAV.')
    return synth


def standard_synth(language):
    if language=='eu':
        # Keep previous explicitly configured Basque engines working.
        legacy=any(os.environ.get(k) for k in ('IXI_BASQUE_PIPER_MODEL','IXI_AHOTTS_VOICE','IXI_AHOTTS_DIR'))
        backend=os.environ.get('IXI_BASQUE_ENGINE','aholab' if legacy else 'styletts2')
        if backend=='styletts2':
            speaker=os.environ.get('IXI_STYLETTS_SPEAKER','maider')
            synth=StyleTTS(speaker=speaker);synth.check(allow_cached=True)
            return synth,(f'Basque narration: HiTZ StyleTTS2, {speaker.title()} reference speaker '
                          '(UPV/EHU / HiTZ). https://huggingface.co/HiTZ/StyleTTS2-eu')
        if backend!='aholab':raise ValueError('IXI_BASQUE_ENGINE must be aholab or styletts2.')
        alternate=os.environ.get('IXI_BASQUE_PIPER_MODEL')
        if alternate:return piper_synth(alternate),'Piper: '+Path(alternate).stem
        voice=os.environ.get('IXI_AHOTTS_VOICE','maider')
        root=os.environ.get('IXI_AHOTTS_DIR',str(DEFAULT_AHOTTS))
        return aholab_synth(root,voice),(
            f'Basque narration: {voice.title()} (HiTZ / Aholab, UPV/EHU, ILENIA). '
            f'https://huggingface.co/HiTZ/TTS-eu_{voice}')
    if language!='en':raise ValueError('Standard narration is English or Basque.')
    model=Path(os.environ.get('IXI_ENGLISH_VOICE_MODEL',str(DEFAULT_MODEL)))
    return piper_synth(model),(
        'English narration: Piper '+model.stem+
        ' (voice resource: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_GB/alba/medium).')


class PreparedSpeech:
    """Pre-synthesize the actual script once before any GUI capture."""
    def __init__(self,synth,folder,language):
        self.synth=synth;self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=True)
        self.language=language;self.clips={};self.durations={}
    def prepare_many(self,texts):
        pending={}
        for text in texts:
            spoken=speech_text(text,self.language)
            if spoken not in self.clips and spoken not in pending:
                pending[spoken]=self.folder/f'{len(self.clips)+len(pending):03}.wav'
        if pending:
            batch=getattr(self.synth,'batch',None)
            if batch:batch(pending.items())
            else:
                for spoken,path in pending.items():self.synth(spoken,path)
            for spoken,path in pending.items():
                with wave.open(str(path),'rb') as wav:duration=wav.getnframes()/wav.getframerate()
                if duration<=0:raise ValueError('Empty speech cue.')
                self.clips[spoken]=path;self.durations[spoken]=duration
    def prepare(self,text):
        self.prepare_many([text])
        return self.durations[speech_text(text,self.language)]
    def __call__(self,spoken,path):
        if spoken not in self.clips:raise ValueError('Speech cue was not prepared: '+spoken)
        shutil.copyfile(self.clips[spoken],path)


def speech_pcm(path, available, max_speed):
    """Resample, fit without truncating, and normalize a spoken cue."""
    with wave.open(str(path),'rb') as wav:
        duration=wav.getnframes()/wav.getframerate()
    if duration<=0:raise ValueError('Synthesizer returned an empty cue.')
    speed=max(1., duration/available*1.02 if duration>available else 1.)
    if speed>max_speed:
        raise ValueError(f'{duration:.2f}s of speech cannot fit in {available:.2f}s (needs {speed:.2f}× speed).')
    filt=f'atempo={speed:.6f}' if speed>1 else 'anull'
    raw=ffmpeg('-i',path,'-af',filt,'-ac','1','-ar',RATE,'-f','s16le','-')
    samples=array('h');samples.frombytes(raw)
    if sys.byteorder!='little':samples.byteswap()
    if not samples or len(samples)>round(available*RATE):
        raise ValueError('Speech did not fit cue after tempo adjustment; no text was truncated.')
    peak=max(abs(v) for v in samples)
    if peak<32:raise ValueError('Synthesizer returned inaudible speech.')
    rms=math.sqrt(sum(v*v for v in samples)/len(samples))
    # Speech RMS near -19 dBFS, capped at -5 dBFS peak to protect headroom.
    gain=min(32767*10**(-19/20)/rms,32767*10**(-5/20)/peak)
    samples=array('h',(round(v*gain) for v in samples))
    if sys.byteorder!='little':samples.byteswap()
    return samples.tobytes(),len(samples)/RATE,speed


def make_narration(cues,duration,synth,path,max_speed=1.35,language='en'):
    """Build a sample-aligned mono speech stem, leaving pauses for sound."""
    events=[];cursor=0
    frames=round(duration*RATE)
    with tempfile.TemporaryDirectory(prefix='ixi-speech-') as tmp, wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','not compressed'))
        batch=getattr(synth,'batch',None)
        if batch:batch((speech_text(text,language),Path(tmp)/f'{i:03}.wav') for i,(_,_,text) in enumerate(cues))
        for i,(a,b,text) in enumerate(cues):
            start=a+.12
            next_start=cues[i+1][0] if i+1<len(cues) else duration
            end=min(b-.12,next_start-.12,duration-1.)
            available=end-start
            if available<=.2 or round(start*RATE)<cursor:
                raise ValueError(f'Cue {i+1} has no usable speech interval.')
            clip=Path(tmp)/f'{i:03}.wav'
            if not batch:synth(speech_text(text,language),clip)
            try:pcm,seconds,speed=speech_pcm(clip,available,max_speed)
            except ValueError as exc:raise ValueError(f'Cue {i+1}: {text!r}: {exc}') from exc
            first=round(start*RATE);length=len(pcm)//2
            out.writeframesraw(b'\0\0'*(first-cursor))
            out.writeframesraw(pcm);cursor=first+length
            events.append({'cue':i+1,'start':first/RATE,'end':cursor/RATE,'speed':speed,'text':text})
        out.writeframesraw(b'\0\0'*(frames-cursor))
    return events


def duck_expression(events, duck_db):
    """A fixed-depth duck, ramping down before speech and recovering afterwards."""
    if not 0<=duck_db<=18:raise ValueError('Ducking must be between 0 and 18 dB.')
    envelope='0'
    for e in events:
        a=e['start'];b=e['end']
        env=f'clip(min((t-{a-.10:.6f})/0.10,({b+.35:.6f}-t)/0.35),0,1)'
        envelope=f'max({envelope},{env})'
    return f'1-{1-10**(-duck_db/20):.8f}*({envelope})'


def video_hash(path):
    return ffmpeg('-i',path,'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-').strip()


def narrate(source,captions,final,synth,duck_db=6,max_speed=1.35,language='en',preview=True):
    source=Path(source).resolve();captions=Path(captions).resolve();final=Path(final).resolve()
    if not source.is_file() or not captions.is_file():raise ValueError('Missing source video or SRT.')
    if final.exists() or final==source:raise ValueError(f'Refusing to overwrite: {final}')
    if not 1<=max_speed<=1.6:raise ValueError('Maximum narration speed must be from 1 to 1.6.')
    if not final.parent.is_dir():raise ValueError('Output directory does not exist.')
    info=probe(source)
    v=next((x for x in info['streams'] if x['codec_type']=='video'),{})
    a=next((x for x in info['streams'] if x['codec_type']=='audio'),{})
    if (v.get('width'),v.get('height'))!=(1920,1080) or a.get('channels')!=2:
        raise ValueError('Expected a 1920×1080 landscape demo with stereo sound.')
    duration=media_duration(source)
    cues=read_srt(captions)
    if cues[-1][1]>duration+.15 or any(b[0]<a[1]-.001 for a,b in zip(cues,cues[1:])):
        raise ValueError('Subtitle timing does not match the video.')
    with tempfile.TemporaryDirectory(prefix='.ixi-narration-',dir=final.parent) as tmp:
        tmp=Path(tmp);stem=tmp/'voice.wav';candidate=tmp/'preview.mp4'
        events=make_narration(cues,duration,synth,stem,max_speed,language)
        print(f'Synthesized {len(events)} cues. Mixing stereo instrument and voice...',flush=True)
        expr=duck_expression(events,duck_db)
        # Exact picture stream is copied. The mono voice is centered; the
        # stereo instrument keeps its stereo field, with 100ms/350ms duck ramps.
        # Limit only combined peaks; disable the limiter's automatic makeup gain.
        filt=(f"[0:a:0]asetpts=PTS-STARTPTS,volume='{expr}':eval=frame[music];"
              "[1:a:0]pan=stereo|c0=c0|c1=c0[voice];"
              "[music][voice]amix=inputs=2:duration=first:normalize=0,"
              "alimiter=limit=0.76:level=0:latency=1[out]")
        ffmpeg('-y','-i',source,'-i',stem,'-filter_complex',filt,
               '-map','0:v:0','-map','[out]','-c:v','copy','-c:a','aac','-b:a','256k',
               '-movflags','+faststart',candidate)
        result=probe(candidate)
        audio=next(x for x in result['streams'] if x['codec_type']=='audio')
        if audio.get('channels')!=2 or abs(media_duration(candidate)-duration)>.20 or video_hash(candidate)!=video_hash(source):
            raise RuntimeError('Narration preview failed video, duration or stereo validation.')
        candidate.replace(final)
    print('Voice '+('preview' if preview else 'mix')+':',final,flush=True)
    if preview:print('Original video and SRTs are unchanged; preview is not selected by the uploader.',flush=True)
    return events
