"""Capture the actual browser viewport and its isolated stereo Pulse/PipeWire sink.

Playwright is optional for native apps. The live sites are not modified,
and no browser storage or physical microphone is reused.
"""
from __future__ import annotations
import json, os, re, subprocess as sp, time
from pathlib import Path
from .recorder import Recorder
from .captions import INTRO
from .util import run, output, sleep, wait_for

class WebRecorder(Recorder):
    kind='web'
    size=(1280,720)
    mobile=False
    baked_language='en'
    url: str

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
        args=['--start-fullscreen','--window-position=0,0',f'--window-size={w},{h}',
              '--force-device-scale-factor=1','--no-first-run','--disable-dev-shm-usage',
              '--autoplay-policy=user-gesture-required']
        # A browser test input cannot ever expose the real microphone to the site.
        # Txalaparta switches immediately to its own built-in virtual player in direct mode.
        if self.mobile:args+=['--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']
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
        response=self.page.goto(self.url,wait_until='domcontentloaded',timeout=60000)
        if response is not None and not response.ok:
            raise RuntimeError(f'Cannot load live web application: HTTP {response.status}')
        self.page.bring_to_front();sleep(1)
        self.fullscreen()
        self.prepare_page()
        self.page.bring_to_front()
        actual=self.page.evaluate('''() => ({width:innerWidth,height:innerHeight,
              touch:navigator.maxTouchPoints,screen:[screen.width,screen.height],url:location.href})''')
        (self.diagnostic/'browser-viewport.json').write_text(json.dumps(actual,indent=2))
        if (actual['width'],actual['height'])!=self.size or (self.mobile and not actual['touch']):
            raise RuntimeError('Browser viewport/emulation did not match profile; see browser-viewport.json.')
        if not self.window_fills_screen():
            raise RuntimeError('Browser lost fullscreen after page preparation; see browser-window.txt.')
        self.snapshot('00-browser')

    def window_fills_screen(self):
        active=output('xdotool','getactivewindow').strip()
        geometry=output('xwininfo','-id',active)
        (self.diagnostic/'browser-window.txt').write_text(geometry)
        def number(label):return int(re.search(rf'{label}:\s*(-?\d+)',geometry)[1])
        return (number('Absolute upper-left X'),number('Absolute upper-left Y'),
                number('Width'),number('Height'))==(0,0,*self.size)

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
        w,h=self.size
        self.raw=self.folder/'capture.mkv';self.t0=time.monotonic()
        self.cap=self.proc('ffmpeg-capture','ffmpeg','-hide_banner','-y','-loglevel','warning',
                           '-thread_queue_size','512','-f','x11grab','-draw_mouse','0' if self.mobile else '1',
                           '-framerate','30','-video_size',f'{w}x{h}','-i',f'{os.environ["DISPLAY"]}+0,0',
                           '-thread_queue_size','1024','-f','pulse','-sample_rate','48000','-channels','2',
                           '-i',self.sink+'.monitor','-c:v','libx264','-preset','ultrafast','-crf','17',
                           '-pix_fmt','yuv420p','-c:a','pcm_s16le',self.raw)
        sleep(1)
        if self.cap.poll() is not None:raise RuntimeError('FFmpeg browser capture failed to start.')
        self.cues=[[0,0,INTRO]];self.scene_name='01-intro';self.hold(5);self.end_scene()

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
