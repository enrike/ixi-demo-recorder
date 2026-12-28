"""Record real classic HTML instruments locally with their actual stereo output."""
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
from urllib.parse import urljoin
from .web import WebRecorder
from .util import sleep, write_sample

ROOT=Path(__file__).resolve().parents[1]
# Actual IDs in the classic ports; every interaction goes through their own UI.
CLASSICS={
    'spindrum':'#audio','lauki':'#play','grainbox':'#start','slicer':'#play',
    'picker':'#start','connector':'#audio',
    'funboxes':'#audio','worms':'#audio','crystals':'#play','viruses':'#play',
    'tree':'#play','micworld':'#play','stocksynth':'#play',
}
ARCHIVES=('ixiquarks',)
SITES={'ixi-home':'https://www.ixi-audio.net/','thor':'https://users.sussex.ac.uk/~thm21/'}

def classic_url(slug):
    base=os.environ.get('IXI_CLASSIC_WEB_ROOT','https://www.ixi-audio.net/classic-web-port/')
    if '://' not in base:
        p=Path(base).expanduser().resolve()
        if (p/'classic-web-port').is_dir():p=p/'classic-web-port'
        return (p/(slug+'.html')).as_uri()
    return base.rstrip('/')+'/'+slug+'.html'

def archive_url(slug):
    if slug!='ixiquarks':raise ValueError('Unknown archive: '+slug)
    return urljoin(classic_url('lauki'),'../content/scrshots/ixiQuarks.jpg')

class ClassicsRecorder(WebRecorder):
    app_name='HistoryClassics'
    size=(1280,720)
    windowed_capture=True
    def prepare_page(self):pass

    def record_archive(self,slug,dest):
        # Original photograph/screenshot from the ixi archive, not a reconstruction.
        page=self.page
        response=page.goto(archive_url(slug),wait_until='load',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        img=page.locator('img').first
        img.wait_for(state='visible')
        page.wait_for_function("document.images[0]?.complete && document.images[0].naturalWidth > 100")
        still=self.folder/(slug+'.png');img.screenshot(path=str(still))
        part=dest.with_suffix('.part.mp4')
        try:
            sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','30',
                '-i',str(still),'-t','20','-vf',
                'scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=0x202020,setsar=1',
                '-an','-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(part)],check=True)
            part.replace(dest)
        finally:part.unlink(missing_ok=True)
        print('Archive screenshot:',dest,flush=True)

    def record_home(self,dest):
        # The real homepage rendered by Chromium, not an X11 screenshot.
        # A page compositor screenshot cannot contain browser-level ESC UI.
        page=self.page
        response=page.goto(SITES['ixi-home'],wait_until='load',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        page.locator('frame[name="body"]').wait_for(state='attached',timeout=20000)
        frame=page.frame(name='body')
        if frame is None:raise RuntimeError('Original ixi homepage body frame missing')
        frame.locator('body').wait_for(state='attached')
        page.wait_for_timeout(1200)
        self.check_windowed_capture()
        still=self.folder/'ixi-home.png'
        page.screenshot(path=str(still))
        part=dest.with_suffix('.part.mp4')
        try:
            sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-loop','1','-framerate','30',
                '-i',str(still),'-t','24','-an','-vf','scale=1920:1080,setsar=1',
                '-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p',
                '-movflags','+faststart',str(part)],check=True)
            part.replace(dest)
        finally:part.unlink(missing_ok=True)
        print('Clean intro homepage:',dest,flush=True)

    def record_site(self,slug,dest):
        if slug=='ixi-home':return self.record_home(dest)
        # Actual personal homepage in a normal Chromium viewport. No website
        # soundtrack is manufactured or imported.
        page=self.page
        response=page.goto(SITES[slug],wait_until='domcontentloaded',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        self.check_windowed_capture()
        x,y=self.capture_origin;w,h=self.size;raw=self.folder/(slug+'.mkv')
        self.cap=self.proc('capture-site-'+slug,'ffmpeg','-hide_banner','-y','-loglevel','warning',
            '-f','x11grab','-draw_mouse','0','-framerate','30','-video_size',f'{w}x{h}',
            '-i',f'{os.environ["DISPLAY"]}+{x},{y}','-c:v','libx264','-preset','ultrafast','-crf','17',
            '-pix_fmt','yuv420p','-an',raw)
        try:
            sleep(9)
            if self.cap.poll() is not None:raise RuntimeError('Website capture did not start')
            page.evaluate("window.scrollBy({top:280,behavior:'smooth'})")
            sleep(7)
        finally:self.close_capture()
        part=dest.with_suffix('.part.mp4')
        try:
            sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),'-an',
                '-vf','scale=1920:1080,setsar=1,fps=30','-c:v','libx264','-preset','veryfast','-crf','18',
                '-pix_fmt','yuv420p','-movflags','+faststart',str(part)],check=True)
            part.replace(dest)
        finally:part.unlink(missing_ok=True)
        print('Personal website recording:',dest,flush=True)

    def prepare_instrument(self,slug):
        page=self.page
        page.locator(CLASSICS[slug]).click()
        if slug=='lauki':
            # The recovered port ships with empty pads. Load the recorder's
            # existing original demo sample through its real file import.
            sample=self.folder/'Mist.wav'
            write_sample(sample,'Mist',4.)
            page.locator('#file').set_input_files(str(sample))
            page.wait_for_function("document.querySelector('#sound')?.value === 'Mist'")
        elif slug=='crystals':
            page.wait_for_function('() => running')
            # Start playback alone creates no crystals. Populate via the actual
            # UI using six visually separated anchors and varying samples.
            page.locator('#rl').uncheck()
            page.locator('#rc').check()
            canvas=page.locator('#stage');box=canvas.bounding_box()
            if not box:raise RuntimeError('SoundCrystals stage not visible')
            points=[(.22,.24),(.48,.25),(.68,.35),(.30,.58),(.52,.67),(.74,.72),
                    (.14,.45),(.45,.44),(.60,.54),(.37,.78),(.80,.48)]
            count=0
            for x,y in points:
                px,py=box['x']+box['width']*x,box['y']+box['height']*y
                if not page.evaluate('([x,y])=>document.elementFromPoint(x,y)===document.querySelector("#stage")',[px,py]):continue
                page.mouse.click(px,py)
                page.locator('#new').click()
                page.wait_for_function('(n) => objects.length >= n',arg=count+1)
                page.locator('#rot').check()
                # Selected crystal has its own sound, level and orbital radii.
                sound=page.locator('#sound')
                n=sound.locator('option').count()
                if n:sound.select_option(index=count%n)
                for selector,fraction in (('#vol',.40),('#rh',.22+.04*(count%3)),('#rv',.18+.04*(count%2))):
                    b=page.locator(selector).bounding_box()
                    if b:page.mouse.click(b['x']+b['width']*fraction,b['y']+b['height']/2)
                count+=1
                if count==6:break
            if count<4:raise RuntimeError('Could not populate the visible SoundCrystals stage')
            page.wait_for_function('() => running && objects.length >= 4 && voiceSet.size > 0')
        elif slug=='viruses':
            page.wait_for_function('() => running')
            # The original stage has five cells, but no moving viruses.
            for i in range(5):
                page.locator('#new').click()
                page.wait_for_function('(n) => viruses.length >= n',arg=i+1)
                sound=page.locator('#sound')
                n=sound.locator('option').count()
                if n:sound.select_option(index=i%n)
            page.wait_for_function('() => running && viruses.length >= 5')
        elif slug=='connector':
            # The recovered pattern4 includes audio but starts with no actors.
            for i in (0,1,2):
                page.locator('#a'+str(i)).click()
                page.wait_for_timeout(350)
        elif slug=='picker':
            # Enable its built-in demo sonification (the original is an OSC controller).
            page.locator('#random').check()
        elif slug=='grainbox':
            page.wait_for_function("document.querySelector('#start')?.textContent === 'stop audio'")

    def perform_instrument(self,slug,canvas):
        page=self.page
        def drag(a,b):
            page.mouse.move(*a)
            page.mouse.down()
            try:page.mouse.move(*b,steps=25)
            finally:page.mouse.up()
        if slug=='lauki':
            # Inspect the actual recovered pad positions; trigger them via clicks.
            points=page.evaluate("() => visibleBoxes().map(b=>[b.x/W,b.y/H])")
            box=canvas.bounding_box()
            candidates=[(box['x']+box['width']*x,box['y']+box['height']*y) for x,y in points
                        if .08<x<.80 and .12<y<.85]
            candidates=[(x,y) for x,y in candidates if page.evaluate(
                '([x,y]) => document.elementFromPoint(x,y) === document.querySelector("#stage")',[x,y])]
            if not candidates:raise RuntimeError('No accessible Lauki pads')
            for x,y in candidates[:6]:
                page.mouse.click(x,y)
                page.wait_for_timeout(1900)
            # Even a pattern with very few accessible pads yields a complete shot.
            page.wait_for_timeout(6000+max(0,6-len(candidates))*1900)
        elif slug=='grainbox':
            # Move actual coloured parameter nodes in both granular fields.
            for which,index,dx,dy in ((0,0,.24,-.12),(1,4,-.17,.23),(0,5,-.2,.18),(1,2,.19,-.17)):
                x,y=page.evaluate("([p,j]) => pads[p].points[j]",[which,index])
                box=page.locator('#pad'+str(which)).bounding_box()
                w,h=box['width']-14,box['height']-14
                start=(box['x']+7+x*w,box['y']+7+(1-y)*h)
                target=(box['x']+7+max(.04,min(.96,x+dx))*w,
                        box['y']+7+max(.04,min(.96,1-y+dy))*h)
                drag(start,target);page.wait_for_timeout(3000)
            page.wait_for_timeout(5000)
        else:
            box=canvas.bounding_box()
            if not box:raise RuntimeError('Classic stage not visible')
            for ax,ay,bx,by in ((.30,.35,.55,.47),(.58,.65,.38,.38),(.42,.34,.68,.62),(.66,.44,.47,.70)):
                coordinates=lambda x,y:(box['x']+box['width']*x,box['y']+box['height']*y)
                drag(coordinates(ax,ay),coordinates(bx,by))
                page.wait_for_timeout(3000)
            sleep(5)

    def record_clip(self,slug,dest):
        page=self.page
        response=page.goto(classic_url(slug),wait_until='load',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        canvas=page.locator('#pad0' if slug=='grainbox' else '#stage')
        canvas.wait_for(state='visible')
        page.wait_for_timeout(1200)
        self.check_windowed_capture()
        self.prepare_instrument(slug)
        self.check_windowed_capture()
        # More than the central canvas: retain movable palettes and controls.
        # Record the full genuine browser surface with no toolbar.
        x,y=self.capture_origin
        w,h=self.size
        raw=self.folder/(slug+'.mkv')
        self.cap=self.proc('capture-'+slug,'ffmpeg','-hide_banner','-y','-loglevel','warning',
            '-thread_queue_size','512','-f','x11grab','-draw_mouse','1','-framerate','30',
            '-video_size',f'{w}x{h}','-i',f'{os.environ["DISPLAY"]}+{x},{y}',
            '-thread_queue_size','1024','-f','pulse','-sample_rate','48000','-channels','2',
            '-i',self.sink+'.monitor','-c:v','libx264','-preset','ultrafast','-crf','17',
            '-pix_fmt','yuv420p','-c:a','pcm_s16le',raw)
        try:
            sleep(1)
            if self.cap.poll() is not None:raise RuntimeError('Capture did not start')
            self.perform_instrument(slug,canvas)
        finally:self.close_capture()
        if slug in ('crystals','viruses'):
            import re
            audio=sp.run(['ffmpeg','-hide_banner','-i',str(raw),'-vn','-af','volumedetect','-f','null','-'],
                         check=True,capture_output=True,text=True).stderr
            peak=re.search(r'max_volume:\s*(-?[\d.]+) dB',audio)
            if not peak or float(peak[1])<-65:
                raise RuntimeError(f'{slug} performance was silent; not caching an empty clip.')
        # The source pixels are never redrawn. Crop only in the montage.
        part=dest.with_suffix('.part.mp4')
        try:
            sp.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-i',str(raw),
                '-map','0:v:0','-map','0:a:0','-vf','scale=1920:1080,setsar=1,fps=30',
                '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3',
                '-c:a','aac','-b:a','192k','-movflags','+faststart',str(part)],check=True)
            part.replace(dest)
        finally:part.unlink(missing_ok=True)
        print('Classic recording:',dest,flush=True)

def capture(root,slugs):
    root=root.resolve();root.mkdir(parents=True,exist_ok=True)
    from .history_montage import classic_clip_name
    slugs=[s for s in slugs if s in (*CLASSICS,*ARCHIVES,*SITES) and not (root/classic_clip_name(s)).is_file()]
    if not slugs:return
    with tempfile.TemporaryDirectory(prefix='ixi-classics-') as tmp:
        rec=ClassicsRecorder('about:blank',Path(tmp))
        try:
            rec.setup()
            for slug in slugs:
                try:
                    if slug in ARCHIVES:rec.record_archive(slug,root/classic_clip_name(slug))
                    elif slug in SITES:rec.record_site(slug,root/classic_clip_name(slug))
                    else:rec.record_clip(slug,root/classic_clip_name(slug))
                except Exception as err:print(f'Classic {slug} skipped: {err}',flush=True)
        finally:rec.cleanup()

def ensure_classics(root):
    from .history_montage import INTRO_SITE,OPENING,PLAN,GAP_PLAN,CLASSIC_CACHE,classic_clip_name
    root=(root/CLASSIC_CACHE).resolve()
    needed={s.split('-',1)[1] for shots in [INTRO_SITE,OPENING,*PLAN.values(),*GAP_PLAN.values()] for s,_,_ in shots if s.startswith(('classic-','site-'))}
    missing=[s for s in (*CLASSICS,*ARCHIVES,*SITES) if s in needed and not (root/classic_clip_name(s)).is_file()]
    if not missing or os.environ.get('IXI_CAPTURE_CLASSICS')=='0':return
    print('Capturing missing or updated history footage (cached locally): '+', '.join(missing),flush=True)
    w,h=ClassicsRecorder.screen_size()
    cmd=['xvfb-run','-a','-s',f'-screen 0 {w}x{h}x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,'-m','engine.history_classics',str(root),*missing]
    try:sp.run(cmd,cwd=ROOT,check=True)
    except (OSError,sp.CalledProcessError) as err:print('Classic capture unavailable: '+str(err),flush=True)

if __name__=='__main__':capture(Path(sys.argv[1]),sys.argv[2:])
