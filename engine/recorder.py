"""Shared X11/JACK capture engine, independent of application scenes."""
from __future__ import annotations
import json, os, re, shutil, signal, subprocess as sp, tempfile, time, traceback
from pathlib import Path
from .util import run, output, sleep, wait_for
from .captions import INTRO, write_captions, encode_narrated_picture, localized_cues, media_duration, NARRATED_LAYOUT, INSTRUMENT_LAYOUT, read_srt
from .narration import standard_synth, PreparedSpeech, narrate

def finalize_cues(cues, duration):
    """Keep the last scene visible until the actual end of the captured media."""
    if not cues or duration <= cues[-1][0]:
        raise ValueError('Capture ended before the final caption could be displayed.')
    cues[-1][1]=duration
    # Do not invent timing for earlier scenes or paper over missing footage.
    if any(b<=a or b>duration for a,b,_ in cues):
        raise ValueError('Caption timing is outside the completed capture.')


class Recorder:
    app_name: str
    geometry_class: type
    min_height=750
    min_width=1260
    title: str
    description: str
    translations: dict
    voiceover = True

    def prepare_files(self): pass
    def prepare_app(self): pass
    def perform(self): raise NotImplementedError

    def __init__(self, binary, folder):
        self.binary=Path(binary).resolve();self.folder=folder.resolve();self.folder.mkdir(parents=True,exist_ok=True)
        self.diagnostic=self.folder/'diagnostics';self.diagnostic.mkdir(exist_ok=True)
        self.cues=[];self.procs=[];self.t0=None;self.cap=None;self.prefix=f'{self.app_name}-vertical' if getattr(self,'vertical',False) else f'{self.app_name}-demo';self.slug=self.app_name.lower()
        self.work=Path(tempfile.mkdtemp(prefix=self.slug+'-demo-'));self.home=self.work/'home';self.home.mkdir()
        for n in ('Music','Documents','.config'): (self.home/n).mkdir()
        self.env=os.environ.copy();self.env.update(HOME=str(self.home),JACK_DEFAULT_SERVER=f'ixi_{self.slug}_demo_{os.getpid()}',JACK_NO_START_SERVER='1',XDG_CONFIG_HOME=str(self.home/'.config'),LANG='C.UTF-8')
        os.environ.update(self.env)
    def proc(self, name, *cmd):
        f=open(self.diagnostic/(name+'.log'),'wb');p=sp.Popen([str(x) for x in cmd],stdout=f,stderr=sp.STDOUT,env=self.env,start_new_session=True);f.close();self.procs.append(p);return p
    def x(self,*cmd):run('xdotool',*cmd,stdout=sp.DEVNULL,timeout=10)
    def click(self,p,button=1):self.x('mousemove',*p,'click',button);sleep(.18)
    def key(self,k):self.x('key','--clearmodifiers',k);sleep(.22)
    def move(self,p):self.x('mousemove',*p)
    def drag(self,a,b,dur=2.2):
        self.move(a);self.x('mousedown',1)
        for i in range(1,33):
            f=i/32;self.move((round(a[0]+(b[0]-a[0])*f),round(a[1]+(b[1]-a[1])*f)));sleep(dur/32)
        self.x('mouseup',1);sleep(.25)
    def ctrl(self,name):self.click(self.controls[name])
    def snapshot(self,name):run('import','-window','root',self.diagnostic/(name+'.png'),stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    def choose(self,path):
        # GTK/Zenity chooser used by JUCE on the desktop installed by the workflow.
        wait_for(lambda:output('xdotool','getactivewindow').strip()!=self.win,'file dialog')
        self.key('ctrl+l');self.x('type','--clearmodifiers','--delay',3,str(path));self.key('Return');sleep(.65)
        if output('xdotool','getactivewindow').strip()!=self.win:self.key('Return')
        wait_for(lambda:output('xdotool','getactivewindow').strip()==self.win,'file dialog close',10);sleep(1.0)
    def menu(self,ctrl,index):
        self.ctrl(ctrl);sleep(.25);self.key('Home')
        for _ in range(index):self.key('Down')
        self.key('Return');sleep(.35)
    def select_combo(self,name,index,count):
        # JUCE's popup does not implement Home as "first item". Selecting by
        # mouse avoids keyboard focus/hover races. These two menus have a
        # single column of equal-height items and fit the Xvfb screen.
        def windows():
            return set(re.findall(r'^\s+(0x[0-9a-f]+)\s',output('xwininfo','-root','-tree'),re.M))
        before=windows()
        x,y=self.controls[name];self.ctrl(name);sleep(.4)
        self.snapshot('menu-'+name)
        candidates=[]
        for win in windows()-before:
            try:
                info=output('xwininfo','-id',win)
                if 'IsViewable' not in info:continue
                def value(label):return int(re.search(rf'{label}:\s*(-?\d+)',info)[1])
                px,py,w,h=(value(k) for k in ('Absolute upper-left X','Absolute upper-left Y','Width','Height'))
                if 40<=w<=400 and 14*count<=h<=42*count+12 and px-15<=x<=px+w+15 and py-30<=y<=py+h+30:
                    candidates.append((w*h,px,py,w,h))
            except Exception:
                continue
        if not candidates:
            # Close the menu, then nudge the focused JUCE ComboBox. Unlike
            # PopupMenu, its Up/Down navigation clamps at the endpoints.
            self.key('Escape');sleep(.3)
            for _ in range(count):self.key('Up')
            for _ in range(index):self.key('Down')
            self.snapshot('menu-'+name+'-selected')
            print(f'{name}: selected index {index} using closed combo navigation',flush=True)
            return
        _,px,py,w,h=min(candidates)
        row=(h-4)/count
        self.click((px+w//2,round(py+2+(index+.5)*row)));sleep(.35)
        self.snapshot('menu-'+name+'-selected')
        print(f'{name}: clicked item {index+1}/{count} in popup {px},{py} {w}x{h}',flush=True)

    def verify_sample_audio(self,path):
        import subprocess
        info=subprocess.run(['ffmpeg','-hide_banner','-i',str(path),'-af','volumedetect','-f','null','-'],
                            capture_output=True,text=True,check=True).stderr
        (self.diagnostic/'resample-volume.txt').write_text(info)
        level=re.search(r'max_volume:\s*(-?[\d.]+) dB',info)
        if not level or float(level[1])< -55:
            raise RuntimeError('Resampled WAV is silent: check menu-source-selected.png and resample-volume.txt.')
        print('Resampled audio peak:',level[1],'dB',flush=True)

    def elapsed(self):return time.monotonic()-self.t0
    def begin(self,name,text):
        now=self.elapsed();print(f'{now:6.1f}: {name}',flush=True)
        if self.cues:self.cues[-1][1]=now
        self.cues.append([now,now,text]);self.scene_name=name
    def hold(self,n):sleep(n)
    def prepare_narration(self):
        if getattr(self,'vertical',False) or getattr(self,'audio_only',False) or not self.voiceover:return
        language=getattr(self,'baked_language','en')
        synth,self.voice_credit=standard_synth(language)
        self.speech=PreparedSpeech(synth,self.work/'prepared-speech',language)
        messages=self.narration_messages
        self.speech_lengths={}
        primary=localized_cues([[0,1,text] for text in messages],self.translations,language)
        print(f'Preparing {len(primary)} narration cues before recording...',flush=True)
        self.speech.prepare_many(spoken for _,_,spoken in primary)
        for text,(_,_,spoken) in zip(messages,primary):
            self.speech_lengths[text]=self.speech.prepare(spoken)
        self.last_narration_caption=messages[-1]

    def end_scene(self):
        if hasattr(self,'speech_lengths') and self.cues:
            start,_,text=self.cues[-1]
            # Leave time for the complete natural-speed sentence, and room
            # for the instrument to be heard before the next scene.
            minimum=self.speech_lengths[text]+1.5
            if text==self.last_narration_caption:minimum=max(5.2,minimum)
            remaining=minimum-(self.elapsed()-start)
            if remaining>0:self.hold(remaining)
        self.snapshot(self.scene_name)
    def geometry(self):
        d=output('xwininfo','-id',self.win)
        def read(k):return int(re.search(rf'{k}:\s*(-?\d+)',d)[1])
        return self.geometry_class(read('Absolute upper-left X'),read('Absolute upper-left Y'),read('Width'),read('Height'))
    def port_lists(self):
        data=output('jack_lsp','-p');ports={};current=None
        for l in data.splitlines():
            if l and not l[0].isspace():current=l.strip();ports[current]=''
            elif current:ports[current]+=' '+l.strip()
        return ports
    def matches_native_client(self,port):
        return self.slug in port.split(':')[0].lower()
    def setup(self):
        if not self.binary.is_file() or not os.access(self.binary,os.X_OK):raise RuntimeError('Executable not found or not executable: '+str(self.binary))
        if not os.environ.get('DISPLAY'):raise RuntimeError('Run under xvfb-run (see README).')
        self.proc('openbox','openbox','--sm-disable');sleep(.6)
        run('xsetroot','-solid','#1b2026');run('xset','s','off')
        self.proc('jack','jackd','-n',self.env['JACK_DEFAULT_SERVER'],'-r','-d','dummy','-r','48000','-p','512')
        wait_for(lambda:output('jack_lsp').strip(),'JACK dummy audio device',20)
        self.prepare_files()
        self.app=self.proc(self.slug,self.binary)
        # JUCE may recreate its X window when it adds the standalone title-bar buttons.
        # Wait until a full-sized client window has held the same XID.
        previous=[None,0.0]
        def stable_window():
            rc=self.app.poll()
            if rc is not None:
                raise RuntimeError(f'{self.app_name} exited during startup (return code {rc}).')
            candidates=output('xdotool','search','--onlyvisible','--name',getattr(self,'native_window_pattern','^'+re.escape(self.app_name)+'$')).strip().splitlines()
            for win in reversed(candidates):
                self.win=win
                try:g=self.geometry()
                except (sp.CalledProcessError,TypeError,ValueError):continue
                if g.w<1200 or g.h<self.min_height-75:continue
                if previous[0]!=win:
                    previous[:]=[win,time.monotonic()]
                    return None
                if time.monotonic()-previous[1]>2.5:return win
            return None
        # A first launch can fail while initializing the new JACK settings on a headless runner;
        # retry once using the settings written on the first attempt, preserving the startup log.
        try:
            self.win=wait_for(stable_window,f'stable {self.app_name} client window',35)
        except RuntimeError as err:
            if self.app.poll() is None:raise
            print(f'First startup failed: {err}; attempting a second launch.',flush=True)
            print((self.diagnostic/(self.slug+'.log')).read_text(errors='replace'),flush=True)
            sleep(1.0);previous[:]=[None,0.0]
            cmd=[str(self.binary)]
            if shutil.which('gdb'):
                cmd=['gdb','--batch','-ex','set pagination off','-ex','run','-ex','thread apply all bt','--args',str(self.binary)]
            self.app=self.proc(self.slug+'-retry',*cmd)
            self.win=wait_for(stable_window,f'stable {self.app_name} client window on retry',40)
        self.x('windowactivate',self.win);sleep(.5)
        # Keep the release's default geometry; resizing as JUCE creates its native peer
        # can invalidate the client XID. Capture the precise actual window bounds.
        self.win=wait_for(stable_window,f'stable {self.app_name} window after activation',12)
        self.geo=self.geometry();self.controls=self.geo.controls()
        if self.geo.h<self.min_height or self.geo.w<self.min_width or self.geo.x<0 or self.geo.y<0:raise RuntimeError(f'Window unexpectedly small: {self.geo.w}x{self.geo.h}')
        self.snapshot('00-window');print('Geometry',vars(self.geo),'Controls',self.controls,flush=True)
        self.prepare_app()
        # Check that the actual JUCE client has registered two output ports.
        def get_outputs():
            ports=self.port_lists();p=[n for n,props in ports.items() if self.matches_native_client(n) and 'output' in props and 'capture' not in n.lower()]
            return sorted(p)[:2] if len(p)>=2 else None
        self.outputs=wait_for(get_outputs,f'two actual {self.app_name} JACK output ports',20)
        print(f'{self.app_name} audio output ports:',self.outputs,flush=True)
        self.move((self.geo.x+40,self.geo.y+35))
    def start_capture(self):
        g=self.geo;w=g.w//2*2;h=g.h//2*2
        (self.diagnostic/'capture-geometry.json').write_text(json.dumps({'rect':[g.x,g.y,g.w,g.h]})+'\n')
        self.raw=self.folder/'capture.mkv';self.t0=time.monotonic()
        self.cap=self.proc('ffmpeg-capture','ffmpeg','-hide_banner','-y','-loglevel','warning','-thread_queue_size','512','-f','x11grab','-draw_mouse','1','-framerate','30','-video_size',f'{w}x{h}','-i',f'{os.environ["DISPLAY"]}+{g.x},{g.y}','-thread_queue_size','1024','-f','jack','-channels','2','-i','ixiDemoCapture','-c:v','libx264','-preset','ultrafast','-crf','17','-pix_fmt','yuv420p','-c:a','pcm_s16le',self.raw)
        def inputs():
            ps=[n for n,props in self.port_lists().items() if n.startswith('ixiDemoCapture:') and 'input' in props];return sorted(ps)[:2] if len(ps)>=2 else None
        ins=wait_for(inputs,'FFmpeg JACK capture ports',10)
        for src,dst in zip(self.outputs,ins):run('jack_connect',src,dst)
        sleep(1);self.cues=[[0,0,getattr(self,'intro_caption',INTRO)]];self.scene_name='01-intro'
        self.capture_intro();self.end_scene()
    def capture_intro(self):
        self.hold(getattr(self,'intro_seconds',5))
    def close_capture(self):
        if self.cap and self.cap.poll() is None:
            self.cap.send_signal(signal.SIGINT)
            try:self.cap.wait(15)
            except sp.TimeoutExpired:self.cap.kill();self.cap.wait()
        self.cap=None
    def audio_by_scene(self, path, duration, name='scene-audio.json', cues=None):
        """Log each recorded cue's audio level to help diagnose silent scenes.

        Levels are diagnostic, not pass/fail thresholds: an intro or an
        intentional mute can be silent. The existing overall and outro
        checks remain mandatory.
        """
        report=[]
        for start,end,caption in self.cues if cues is None else cues:
            end=min(end,duration)
            if end<=start:continue
            info=sp.run(['ffmpeg','-hide_banner','-ss',str(start),'-i',str(path),
                         '-t',str(end-start),'-vn','-af','volumedetect','-f','null','-'],
                        capture_output=True,text=True,check=True).stderr
            mean=re.search(r'mean_volume:\s*(-?[\d.]+) dB',info)
            peak=re.search(r'max_volume:\s*(-?[\d.]+) dB',info)
            report.append({'start':round(start,3),'end':round(end,3),'caption':caption,
                           'mean_dbfs':float(mean[1]) if mean else None,
                           'peak_dbfs':float(peak[1]) if peak else None})
        (self.diagnostic/name).write_text(json.dumps(report,indent=2),encoding='utf-8')

    def check_raw_audio(self):
        # Do not let gain normalization hide a silent or clipped native capture.
        duration=float(output('ffprobe','-v','error','-show_entries','format=duration',
                              '-of','default=noprint_wrappers=1:nokey=1',self.raw).strip())
        for name,seek,length in [('raw-volume',0,duration),('raw-outro-volume',max(0,duration-8),6)]:
            info=sp.run(['ffmpeg','-hide_banner','-ss',str(seek),'-i',str(self.raw),'-t',str(length),
                         '-vn','-af','volumedetect','-f','null','-'],
                        capture_output=True,text=True,check=True).stderr
            (self.diagnostic/(name+'.txt')).write_text(info)
            mean=re.search(r'mean_volume:\s*(-?[\d.]+) dB',info)
            peak=re.search(r'max_volume:\s*(-?[\d.]+) dB',info)
            if not mean or not peak or float(mean[1]) < -57:
                raise RuntimeError(f'Native audio silence: inspect {name}.txt before normalizing.')
            if float(peak[1]) > -.1:
                raise RuntimeError(f'Possible clipping in native audio: inspect {name}.txt before normalizing.')

    def finish_history_clip(self):
        """Keep the original complete short performance: full GUI and clean stereo."""
        self.check_raw_audio()
        from .history_audio import audio_activity
        length=media_duration(self.raw)
        if length<25 or sum(max(0,min(b,length-7)-max(a,8)) for a,b in audio_activity(self.raw))<2:
            raise RuntimeError('No sufficiently audible interior of the short history performance.')
        write_captions(self.cues,self.diagnostic,self.prefix,self.translations)
        self.audio_by_scene(self.raw,length)
        target=self.diagnostic/'history-source.mkv'
        if target.exists():raise ValueError('Refusing to overwrite an existing history source.')
        self.raw.replace(target)
        (self.diagnostic/'history-source.json').write_text(json.dumps({
            'app':self.app_name,'source':'real-short-performance','narration':False,
            'duration':length},indent=2)+'\n')
        print('Clean history performance:',target,flush=True)

    def finish(self, keep_raw=False):
        self.close_capture()
        finalize_cues(self.cues,media_duration(self.raw))
        if getattr(self,'history_clip',False):
            self.finish_history_clip()
            return
        vertical=getattr(self,'vertical',False)
        # Keep cue timings for diagnostics/recovery, not selectable subtitles
        # alongside the short social video.
        write_captions(self.cues,self.diagnostic if vertical else self.folder,self.prefix,self.translations)
        vertical_captions=vertical and getattr(self,'vertical_captions',False)
        if vertical_captions:write_captions(self.cues,self.folder,self.prefix,self.translations)
        final=self.folder/(self.prefix+('.mp4' if vertical else '-hybrid.mp4'))
        # Keep the encoded candidate out of the delivery folder until ALL checks pass.
        candidate=self.diagnostic/'unvalidated-hybrid.mp4'
        silent_website=bool(getattr(self,'silence_website_audio',False))
        if not silent_website:self.check_raw_audio()
        else:(self.diagnostic/'raw-volume.txt').write_text('Website audio intentionally discarded; narration and genuine app cutaways only.\n')
        language=getattr(self,'baked_language','en')
        baked=localized_cues(self.cues,self.translations,language)
        if vertical:
            from .vertical import encode_vertical
            encode_vertical(self.raw,candidate,self.cues,self.app_name,
                            audio_options=getattr(self,'audio_options',None),
                            url=getattr(self,'social_url','www.ixi-audio.net'),demo_cues=baked if vertical_captions else None)
        else:
            clean=self.diagnostic/'unvalidated-picture.mp4'
            encode_narrated_picture(self.raw,clean,audio_options=getattr(self,'audio_options',None),
                                    url_margin=getattr(self,'closing_url_margin',None),silent_audio=silent_website)
            if candidate.exists():candidate.unlink()  # stale unvalidated output from a failed render
            if self.voiceover:
                if hasattr(self,'speech'):
                    synth=self.speech
                else:
                    synth,self.voice_credit=standard_synth(language)  # recovery uses recorded timings
                events=narrate(clean,self.folder/(self.prefix+'-'+language+'.srt'),candidate,synth,
                               language=language,preview=False)
                (self.diagnostic/'narration.json').write_text(json.dumps(events,indent=2)+'\n')
                # Narrated captions follow the actual spoken intervals.
                write_captions([[e['start'],e['end'],cue[2]] for e,cue in zip(events,self.cues)],
                               self.folder,self.prefix,self.translations)
                self.description+='\n'+self.voice_credit+'\n'
            if not hasattr(self,'edit_picture'):
                run('ffmpeg','-hide_banner','-loglevel','error','-y','-i',clean,'-map','0:a:0','-c:a','copy',self.diagnostic/'app-audio.m4a')
            if self.voiceover:
                clean.unlink(missing_ok=True)
                if hasattr(self,'edit_picture'):self.edit_picture(candidate,events)
            else:
                # The clean picture already carries the normalized, faded real
                # stereo audio. Keep the four original scene-timed SRTs.
                clean.replace(candidate)
                self.description+='\nAudio: original instrument sound only; no narration.\n'
        meta=json.loads(output('ffprobe','-v','error','-show_streams','-show_format','-of','json',candidate));(self.diagnostic/'ffprobe.json').write_text(json.dumps(meta,indent=2))
        vid=next(s for s in meta['streams'] if s['codec_type']=='video');audio=next(s for s in meta['streams'] if s['codec_type']=='audio');assert (vid['width'],vid['height'])==((1080,1920) if vertical else (1920,1080)) and audio['channels']==2
        loud=sp.run(['ffmpeg','-hide_banner','-i',str(candidate),'-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True).stderr
        (self.diagnostic/'volume.txt').write_text(loud);m=re.search(r'mean_volume:\s*(-?[\d.]+) dB',loud);p=re.search(r'max_volume:\s*(-?[\d.]+) dB',loud)
        duration=float(meta['format']['duration'])
        self.audio_by_scene(candidate,duration,cues=getattr(self,'delivery_cues',None))
        if not m or not p or float(m[1])< -57 or float(p[1])>-0.1:raise RuntimeError('Audio silence or possible clipping: inspect diagnostics before delivery.')
        if duration<(25 if vertical else 60):raise RuntimeError('Capture too short.')
        # Detect a silent outro independently of the overall recording level.
        tail=sp.run(['ffmpeg','-hide_banner','-ss',str(max(0,duration-8)),'-i',str(candidate),
                     '-t','6','-vn','-af','volumedetect','-f','null','-'],capture_output=True,text=True,check=True).stderr
        (self.diagnostic/'outro-volume.txt').write_text(tail)
        tail_mean=re.search(r'mean_volume:\s*(-?[\d.]+) dB',tail)
        if silent_website:
            # The quiet homepage tail is intentional; the final spoken URL
            # must nevertheless be audible at its actual subtitle timing.
            start,end,_=read_srt(self.folder/(self.prefix+'-'+language+'.srt'))[-1]
            last=sp.run(['ffmpeg','-hide_banner','-ss',str(start),'-i',str(candidate),
                         '-t',str(end-start),'-vn','-af','volumedetect','-f','null','-'],
                        capture_output=True,text=True,check=True).stderr
            (self.diagnostic/'outro-narration-volume.txt').write_text(last)
            level=re.search(r'mean_volume:\s*(-?[\d.]+) dB',last)
            if not level or float(level[1])< -57:raise RuntimeError('Final documentary narration is silent.')
        elif not tail_mean or float(tail_mean[1])< -57:raise RuntimeError('Audio is silent during the outro: inspect diagnostics before delivery.')
        if vertical:
            from .stills import export_stills
            export_stills(self.raw,self.folder,self.diagnostic,self.cues,self.still_plan,self.app_name)
            short_title=self.app_name+' | ixi audio'
            # Avoid a long tutorial description in the short social caption.
            short_description=self.description.split('. ')[0]+'.\nwww.ixi-audio.net\n#ixiaudio #experimentalmusic #soundart'
            (self.folder/'Instagram.txt').write_text(short_title+'\n\n'+short_description+'\n',encoding='utf-8')
            (self.folder/'YouTube.txt').write_text(short_title+' #Shorts\n\n'+short_description+'\nSuggested visibility: Unlisted\n',encoding='utf-8')
        else:
            (self.folder/'YouTube.txt').write_text(self.title+'\n\n'+self.description+'\nSuggested visibility: Unlisted\n')
        thumbnail_time=next(((a+b)/2 for a,b,text in getattr(self,'delivery_cues',self.cues) if text==getattr(self,'thumbnail_caption',None)),35)
        run('ffmpeg','-hide_banner','-loglevel','error','-y','-ss',str(min(thumbnail_time,duration-1)),'-i',candidate,'-frames:v','1',self.folder/'thumbnail-preview.jpg')
        if not vertical:
            (self.diagnostic/'landscape-layout.json').write_text(json.dumps({'layout':NARRATED_LAYOUT if self.voiceover else INSTRUMENT_LAYOUT,'primary_language':language})+'\n')
        candidate.replace(final)
        if not keep_raw:self.raw.unlink(missing_ok=True)
        print('Full-screen social video generated; visually review before publishing.' if vertical else
              ('Narrated' if self.voiceover else 'Instrument-only')+' full-height landscape recording and four optional SRTs generated; visually review before publishing.',flush=True)
    def cleanup(self):
        self.close_capture()
        for p in reversed(self.procs):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM);p.wait(4)
                except (ProcessLookupError,sp.TimeoutExpired):
                    if p.poll() is None:os.killpg(p.pid,signal.SIGKILL)
        shutil.rmtree(self.work,ignore_errors=True)
    def run(self):
        try:self.prepare_narration();self.setup();self.start_capture();self.perform();self.finish()
        except BaseException:
            (self.diagnostic/'error.txt').write_text(traceback.format_exc())
            try:self.snapshot('99-failure')
            except Exception:pass
            for name in (self.slug,self.slug+'-retry','jack','openbox','ffmpeg-capture'):
                path=self.diagnostic/(name+'.log')
                if path.exists():print(f'--- {name}.log ---\n{path.read_text(errors="replace")[-4000:]}',flush=True)
            if hasattr(self,'app'):print(f'{self.app_name} process return code:',self.app.poll(),flush=True)
            # Retain the real recording even if a late scene assertion fails.
            # It is a diagnostic only, never the approved final video.
            self.close_capture()
            if hasattr(self,'raw') and self.raw.is_file():
                partial=self.diagnostic/'partial-capture.mkv'
                shutil.move(self.raw,partial)
                if self.cues:
                    try:
                        duration=float(output('ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',partial).strip())
                        if self.cues[-1][1]<=self.cues[-1][0]:
                            self.cues[-1][1]=min(self.elapsed(),duration)
                        # Keep exact timestamps even when the interrupted last cue
                        # has zero duration and cannot be written as SRT.
                        (self.diagnostic/'partial-cues.json').write_text(json.dumps(self.cues,indent=2)+'\n')
                        self.audio_by_scene(partial,duration,'scene-audio-partial.json')
                        write_captions(self.cues,self.diagnostic,self.prefix,self.translations)
                    except Exception:
                        (self.diagnostic/'partial-diagnostics-error.txt').write_text(traceback.format_exc())
            raise
        finally:self.cleanup()








