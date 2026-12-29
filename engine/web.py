"""Capture the actual browser viewport and its isolated stereo Pulse/PipeWire sink.

Playwright is optional for native apps. The live sites are not modified,
and no browser storage or physical microphone is reused.
"""
from __future__ import annotations
import json, math, os, re, subprocess as sp, time
from pathlib import Path
from .recorder import Recorder
from .captions import INTRO
from .util import run, output, sleep, wait_for

# Optional capture-only headroom before the browser's hardware destination.
# Route all existing destination connections through one *linear* GainNode
# for each AudioContext. Leave detector, samples, timing, relative gains
# and all other audio graph connections unchanged.
PLAYBACK_HEADROOM_JS = """(level) => {
    if (!(level > 0 && level <= 1)) throw new Error('Invalid capture gain');
    if (window.__ixiCaptureHeadroom) throw new Error('Capture gain already installed');
    const original = AudioNode.prototype.connect;
    const buses = new WeakMap();
    const status = { gain: level, destinations: 0, connections: 0 };
    AudioNode.prototype.connect = function(destination, ...ports) {
        if (this.context && destination === this.context.destination) {
            let bus = buses.get(destination);
            if (!bus) {
                bus = this.context.createGain();
                bus.gain.value = level;
                Reflect.apply(original,bus,[destination]);
                buses.set(destination,bus);
                status.destinations++;
            }
            Reflect.apply(original,this,[bus,...ports]);
            status.connections++;
            return destination;
        }
        return Reflect.apply(original,this,[destination,...ports]);
    };
    window.__ixiCaptureHeadroom = status;
}"""


class WebRecorder(Recorder):
    kind='web'
    size=(1280,720)
    mobile=False
    windowed_capture=False
    baked_language='en'
    url: str

    @classmethod
    def screen_size(cls):
        # Chromium cannot open an ordinary desktop window as narrow as a phone.
        # Give it room for the real mobile viewport and its browser chrome.
        if cls.mobile:return (900,1050)
        if cls.windowed_capture:return (cls.size[0]+320,cls.size[1]+240)
        return cls.size

    def __init__(self,url,folder):
        self.host_audio_env=os.environ.copy()
        self.host_audio_env['LC_ALL']='C'
        browser_cache=os.environ.get('PLAYWRIGHT_BROWSERS_PATH',str(Path(os.environ.get('XDG_CACHE_HOME',Path.home()/'.cache'))/'ms-playwright'))
        cookie=Path(os.environ.get('PULSE_COOKIE', Path(os.environ.get('XDG_CONFIG_HOME',Path.home()/'.config'))/'pulse/cookie'))
        super().__init__('web-browser',folder)
        self.env['PLAYWRIGHT_BROWSERS_PATH']=browser_cache
        if cookie.is_file():self.env['PULSE_COOKIE']=str(cookie)
        os.environ.update(self.env)
        self.url=url
        self.sink=f'ixi_demo_{os.getpid()}'
        self.module_id=None
        self.browser=None
        self.pw=None
        self.page=None
        self.capture_origin=(0,0)

    def pactl(self,*args):
        return sp.run(['pactl',*args],env=self.host_audio_env,capture_output=True,text=True,check=True).stdout

    def setup(self):
        # Create a temporary sink without changing the existing default sink/source.
        # The browser alone inherits PULSE_SINK; the host audio stack is untouched.
        info=self.pactl('info')
        server=re.search(r'^Server String:\s*(.+)$',info,re.M)
        if server and server[1].strip():self.env['PULSE_SERVER']=server[1].strip()
        self.module_id=self.pactl('load-module','module-null-sink',
                                  'sink_name='+self.sink,'rate=48000','channels=2',
                                  'sink_properties=device.description='+self.sink).strip()
        self.env.update(PULSE_SINK=self.sink,PULSE_SOURCE=self.sink+'.monitor')
        os.environ.update(self.env)
        self.pactl('list','short','sources')
        self.proc('openbox','openbox','--sm-disable');sleep(.5)
        run('xsetroot','-solid','#1b2026');run('xset','s','off')
        # Import lazily so desktop-only installations need not install Playwright.
        from playwright.sync_api import sync_playwright
        self.pw=sync_playwright().start()
        w,h=self.size
        sw,sh=self.screen_size()
        args=['--window-position=0,0',f'--window-size={sw},{sh}',
              '--force-device-scale-factor=1','--no-first-run','--disable-dev-shm-usage',
              '--autoplay-policy=user-gesture-required']
        # A browser test input cannot ever expose the real microphone to the site.
        # Txalaparta switches immediately to its own built-in virtual player in direct mode.
        if self.mobile:args+=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']
        elif not self.windowed_capture:args+=['--start-fullscreen']
        self.browser=self.pw.chromium.launch(headless=False,args=args,env=self.env,
                                              ignore_default_args=['--mute-audio'])
        context=self.browser.new_context(viewport={'width':w,'height':h},
                                        screen={'width':w,'height':h},device_scale_factor=1,
                                        is_mobile=self.mobile,has_touch=self.mobile,
                                        accept_downloads=True)
        self.page=context.new_page()
        self.page.set_default_timeout(12000)
        self.page.on('pageerror',lambda err:self.log('pageerror: '+str(err)))
        self.page.on('console',lambda msg:self.log(msg.type+': '+msg.text) if msg.type in ('warning','error') else None)
        if self.windowed_capture:
            # Calibrate on a plain document in the same NORMAL window, before
            # navigating to the live site (the historic site is a frameset).
            # Never enter browser fullscreen, so its ESC prompt cannot appear.
            self.page.bring_to_front();sleep(1)
            self.enlarge_mobile_window()
            self.capture_origin=self.locate_mobile_viewport()
            self.capture_window=self.windowed_geometry()
        response=self.page.goto(self.url,wait_until='domcontentloaded',timeout=60000)
        if response is not None and not response.ok:
            raise RuntimeError(f'Cannot load live web application: HTTP {response.status}')
        self.page.bring_to_front();sleep(1)
        if not self.mobile and not self.windowed_capture:self.fullscreen()
        self.prepare_page()
        self.page.bring_to_front()
        if self.mobile:self.enlarge_mobile_window()
        actual=self.page.evaluate('''() => ({width:innerWidth,height:innerHeight,
              touch:navigator.maxTouchPoints,screen:[screen.width,screen.height],url:location.href})''')
        (self.diagnostic/'browser-viewport.json').write_text(json.dumps(actual,indent=2))
        if (actual['width'],actual['height'])!=self.size or (self.mobile and not actual['touch']):
            raise RuntimeError('Browser viewport/emulation did not match profile; see browser-viewport.json.')
        if self.mobile:
            self.window_fills_screen() # save actual outer geometry for diagnostics
            self.capture_origin=self.locate_mobile_viewport()
        elif self.windowed_capture:self.check_windowed_capture()
        else:self.settle_fullscreen()
        self.snapshot('00-browser')

    def enlarge_mobile_window(self):
        # Playwright sizes the outer window to viewport + an estimated Chrome
        # toolbar height. On real X11 the estimate can leave 12 px clipped.
        # Resize the already-created normal window, preserving the emulated
        # viewport metrics. Leave generous space below the page.
        sw,sh=self.screen_size();w,h=self.size
        target_w=min(sw-24,w+260);target_h=min(sh-24,h+156)
        active=output('xdotool','getactivewindow').strip()
        def ready():
            geometry=output('xwininfo','-id',active)
            (self.diagnostic/'browser-window.txt').write_text(geometry)
            def number(label):return int(re.search(rf'{label}:\s*(-?\d+)',geometry)[1])
            return number('Width')>=w+80 and number('Height')>=h+130
        # A normal browser is mandatory for the history recorder, even if an
        # unusually sized maximized host already satisfies the dimensions.
        if self.windowed_capture:
            session=self.page.context.new_cdp_session(self.page)
            try:
                win=session.send('Browser.getWindowForTarget')
                if win['bounds'].get('windowState')!='normal':
                    session.send('Browser.setWindowBounds',{'windowId':win['windowId'],
                                 'bounds':{'windowState':'normal'}})
                    self.page.wait_for_timeout(500)
            finally:session.detach()
        if not ready():
            session=self.page.context.new_cdp_session(self.page)
            try:
                win=session.send('Browser.getWindowForTarget')
                if win['bounds'].get('windowState')!='normal':
                    session.send('Browser.setWindowBounds',{'windowId':win['windowId'],
                                 'bounds':{'windowState':'normal'}})
                    self.page.wait_for_timeout(300)
                session.send('Browser.setWindowBounds',{'windowId':win['windowId'],
                             'bounds':{'left':0,'top':0,'width':target_w,'height':target_h}})
            except Exception as err:
                self.log('Mobile host CDP resize: '+str(err))
            finally:session.detach()
            try:wait_for(ready,'larger Chromium mobile host window',5)
            except RuntimeError:
                run('xdotool','windowsize',active,target_w,target_h)
                wait_for(ready,'larger Chromium mobile host window (X11)',5)
        self.page.wait_for_timeout(500)

    @staticmethod
    def locate_colour_rect(raw, screen, size, colour):
        """Locate an unscaled, unobscured viewport rectangle in a root RGB image."""
        sw,sh=screen;w,h=size
        if len(raw)!=sw*sh*3:raise ValueError('Unexpected root screenshot dimensions')
        # X11 and Chrome can apply a colour-profile conversion. Identify the
        # dominant nearby solid colour in the raw screenshot before enforcing
        # exact pixel geometry. Keep the tolerance narrow and verify all rows.
        from collections import Counter
        candidates=Counter()
        for y in range(0,sh,12):
            for x in range(0,sw,12):
                i=(y*sw+x)*3;pixel=raw[i:i+3]
                if all(abs(a-b)<=24 for a,b in zip(pixel,colour)):candidates[pixel]+=1
        if candidates:colour=candidates.most_common(1)[0][0]
        colour=bytes(colour)
        pattern=colour*w
        matches=[]
        for y in range(sh):
            row=raw[y*sw*3:(y+1)*sw*3]
            x=row.find(pattern)
            if x<0 or x%3:continue
            if (x>=3 and row[x-3:x]==colour) or row[x+len(pattern):x+len(pattern)+3]==colour:
                continue
            matches.append((x//3,y))
        if len(matches)==h and all(x==matches[0][0] and y==matches[0][1]+i
                                   for i,(x,y) in enumerate(matches)):
            return matches[0]
        raise ValueError('Browser viewport is clipped, scaled or obscured.')

    def locate_mobile_viewport(self):
        # Before recording, briefly cover the live page with a solid calibration
        # rectangle. This identifies the actual X11 pixel origin of the mobile
        # viewport without assuming toolbar height, window borders or centering.
        # The overlay is always removed and never appears in the recording.
        w,h=self.size;colour=(41,237,177)
        marker=self.page.evaluate_handle("""({w,h,colour}) => {
            const e=document.createElement('div');
            e.style.cssText='all:initial!important;position:fixed!important;top:0!important;left:0!important;'
                +'width:'+w+'px!important;height:'+h+'px!important;'
                +'background:rgb('+colour.join(',')+')!important;z-index:2147483647!important;'
                +'pointer-events:none!important;display:block!important;opacity:1!important;'
                +'margin:0!important;padding:0!important;border:0!important;box-shadow:none!important;';
            document.documentElement.append(e);return e;
        }""",{'w':w,'h':h,'colour':list(colour)})
        try:
            self.page.wait_for_timeout(600)
            raw=sp.run(['import','-window','root','-depth','8','rgb:-'],check=True,
                       stdout=sp.PIPE,stderr=sp.PIPE).stdout
            try:origin=self.locate_colour_rect(raw,self.screen_size(),self.size,colour)
            except ValueError as err:
                name='windowed-calibration-failed' if self.windowed_capture else 'mobile-calibration-failed'
                self.snapshot(name)
                raise RuntimeError(str(err)+f' See diagnostics/{name}.png.') from err
            marker_file='windowed-capture.json' if self.windowed_capture else 'mobile-capture.json'
            (self.diagnostic/marker_file).write_text(json.dumps({
                'screen':self.screen_size(),'viewport':self.size,'origin':origin},indent=2))
            return origin
        finally:
            marker.evaluate('(e)=>e.remove()')
            marker.dispose()
            self.page.wait_for_timeout(300)

    def windowed_geometry(self):
        """Check that the calibrated X11 host remains the same normal window."""
        session=self.page.context.new_cdp_session(self.page)
        try:
            bounds=session.send('Browser.getWindowForTarget')['bounds']
        finally:session.detach()
        if bounds.get('windowState')!='normal':
            raise RuntimeError('Browser entered fullscreen or changed window mode; capture stopped.')
        active=output('xdotool','getactivewindow').strip()
        geometry=output('xwininfo','-id',active)
        def number(label):return int(re.search(rf'{label}:\s*(-?\d+)',geometry)[1])
        return (active,*(number(k) for k in ('Absolute upper-left X','Absolute upper-left Y','Width','Height')))

    def check_windowed_capture(self):
        if self.windowed_geometry()!=self.capture_window:
            raise RuntimeError('Calibrated browser window moved or resized; capture stopped.')
        viewport=self.page.evaluate('() => [innerWidth,innerHeight,Boolean(document.fullscreenElement)]')
        if tuple(viewport)!=(*self.size,False):
            raise RuntimeError('Browser viewport changed or entered web fullscreen; capture stopped.')

    def window_fills_screen(self):
        active=output('xdotool','getactivewindow').strip()
        geometry=output('xwininfo','-id',active)
        (self.diagnostic/'browser-window.txt').write_text(geometry)
        def number(label):return int(re.search(rf'{label}:\s*(-?\d+)',geometry)[1])
        return (number('Absolute upper-left X'),number('Absolute upper-left Y'),
                number('Width'),number('Height'))==(0,0,*self.size)

    def settle_fullscreen(self):
        # Chromium draws the temporary "Press Esc to exit fullscreen" bubble
        # outside the DOM. Wait for it to disappear *before* X11 capture and
        # before the narration clock starts. Keep the pointer off the top edge
        # (where Chromium may show fullscreen controls again).
        if not self.window_fills_screen():
            raise RuntimeError('Browser lost fullscreen after page preparation; see browser-window.txt.')
        pointer=output('xdotool','getmouselocation','--shell')
        y=re.search(r'^Y=(-?\d+)$',pointer,re.M)
        if y and int(y[1])<40:
            w,h=self.size;run('xdotool','mousemove',w-2,h-2)
        sleep(10)
        if not self.window_fills_screen():
            raise RuntimeError('Browser lost fullscreen while waiting for startup chrome to disappear; see browser-window.txt.')

    def fullscreen(self):
        # Startup fullscreen alone is insufficient: Playwright creates the page after
        # startup and may size its outer window to viewport + browser chrome.
        # Move the existing browser window into true fullscreen, then wait
        # for Openbox to apply the geometry before recording the X11 root.
        cdp=self.page.context.new_cdp_session(self.page)
        win=cdp.send('Browser.getWindowForTarget')
        wid=win['windowId']
        (self.diagnostic/'browser-window-before.json').write_text(json.dumps(win,indent=2))
        def set_state(state):
            cdp.send('Browser.setWindowBounds',{'windowId':wid,'bounds':{'windowState':state}})
        def ready():
            bounds=cdp.send('Browser.getWindowBounds',{'windowId':wid})
            (self.diagnostic/'browser-window-cdp.json').write_text(json.dumps(bounds,indent=2))
            return self.window_fills_screen() and bounds['bounds'].get('windowState')=='fullscreen'
        try:
            if ready():return
            # Reset a stale fullscreen state to let the window manager
            # apply the transition again with the page's actual window.
            if win['bounds'].get('windowState')!='normal':
                set_state('normal');sleep(.5)
            set_state('fullscreen')
            try:wait_for(ready,'Chromium fullscreen geometry',8);return
            except RuntimeError:
                # A normal Chrome window can also enter fullscreen via its
                # real keyboard shortcut. Do not toggle an already-fullscreen state.
                self.page.bring_to_front()
                if cdp.send('Browser.getWindowBounds',{'windowId':wid})['bounds'].get('windowState')=='fullscreen':
                    set_state('normal');sleep(.5)
                run('xdotool','key','F11')
                wait_for(ready,'Chromium fullscreen geometry (F11)',8)
        finally:cdp.detach()


    def log(self,line):
        with (self.diagnostic/'browser.log').open('a',encoding='utf-8') as f:f.write(line+'\n')

    def snapshot(self,name):
        if self.page is None:
            super().snapshot(name)
        else:
            # Capture the actual X11 surface, including any unexpected browser chrome.
            super().snapshot(name)

    def prepare_page(self):pass

    def start_capture(self):
        if self.windowed_capture:self.check_windowed_capture()
        w,h=self.size;x,y=self.capture_origin
        (self.diagnostic/'capture-geometry.json').write_text(json.dumps({'rect':[x,y,w,h]})+'\n')
        self.raw=self.folder/'capture.mkv';self.t0=time.monotonic()
        self.cap=self.proc('ffmpeg-capture','ffmpeg','-hide_banner','-y','-loglevel','warning',
                           '-thread_queue_size','512','-f','x11grab','-draw_mouse','0' if self.mobile else '1',
                           '-framerate','30','-video_size',f'{w}x{h}','-i',f'{os.environ["DISPLAY"]}+{x},{y}',
                           '-thread_queue_size','1024','-f','pulse','-sample_rate','48000','-channels','2',
                           '-i',self.sink+'.monitor','-c:v','libx264','-preset','ultrafast','-crf','17',
                           '-pix_fmt','yuv420p','-c:a','pcm_s16le',self.raw)
        sleep(1)
        if self.cap.poll() is not None:raise RuntimeError('FFmpeg browser capture failed to start.')
        self.cues=[[0,0,getattr(self,'intro_caption',INTRO)]];self.scene_name='01-intro';self.hold(getattr(self,'intro_seconds',5));self.end_scene()

    def reserve_playback_headroom(self,gain):
        """Install fixed output attenuation before the page starts Web Audio."""
        self.page.evaluate(PLAYBACK_HEADROOM_JS,gain)

    def verify_playback_headroom(self,min_connections=1):
        info=self.page.evaluate("window.__ixiCaptureHeadroom || null")
        (self.diagnostic/'browser-headroom.json').write_text(json.dumps(info,indent=2))
        if not info or info['destinations']<1 or info['connections']<min_connections:
            raise RuntimeError('Capture headroom was not applied to the real playback routes.')
        print(f"Browser playback headroom: {20*math.log10(info['gain']):.1f} dB before capture.",flush=True)

    def verify_audio_route(self):
        def routing():
            sinks=self.pactl('list','short','sinks').splitlines()
            sink=next((x.split()[0] for x in sinks if len(x.split())>1 and x.split()[1]==self.sink),None)
            if sink is None:return None
            inputs=self.pactl('list','short','sink-inputs')
            if any(len(line.split())>1 and line.split()[1]==sink for line in inputs.splitlines()):return inputs
        info=wait_for(routing,'browser audio stream on the temporary sink',15)
        (self.diagnostic/'pulse-route.txt').write_text(info)

    def tap(self,selector):
        locator=self.page.locator(selector)
        locator.scroll_into_view_if_needed()
        if self.mobile:locator.tap()
        else:locator.click()
        self.hold(.3)

    def select(self,selector,value):
        self.page.locator(selector).scroll_into_view_if_needed()
        self.page.locator(selector).select_option(value)
        self.hold(.4)

    def range(self,selector,value,seconds=1.6):
        # Manipulate the actual visible range input, with real input/change events.
        # Interpolate for a legible on-screen slider movement.
        el=self.page.locator(selector)
        el.scroll_into_view_if_needed()
        if not el.is_visible():raise RuntimeError('Hidden range: '+selector)
        if not self.mobile:el.hover()
        start=float(el.input_value())
        steps=max(1,round(seconds*15))
        for i in range(1,steps+1):
            el.evaluate('''(e,v)=>{e.value=String(v);
                e.dispatchEvent(new Event('input',{bubbles:true}));}''',start+(value-start)*i/steps)
            self.hold(seconds/steps)
        el.evaluate("(e)=>e.dispatchEvent(new Event('change',{bubbles:true}))")
        self.hold(.2)

    def scroll_top(self):
        self.page.evaluate("window.scrollTo({top:0,behavior:'smooth'})")
        self.hold(.9)

    def cleanup(self):
        try:
            if self.browser:self.browser.close()
        finally:
            try:
                if self.pw:self.pw.stop()
            finally:
                try:
                    if self.module_id:self.pactl('unload-module',self.module_id)
                except (OSError,sp.SubprocessError) as err:
                    self.log('Temporary sink cleanup: '+str(err))
                super().cleanup()


