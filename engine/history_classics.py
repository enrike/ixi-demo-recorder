"""Record real classic HTML instruments locally with their actual stereo output."""
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
from .web import WebRecorder
from .history_assets import ARCHIVES, prepare_archives, prepare_local_ixiquarks, prepare_threnoscope
from .history_site import site_content
from .util import sleep, write_sample

ROOT=Path(__file__).resolve().parents[1]
# Actual IDs in the classic ports; every interaction goes through their own UI.
CLASSICS={
    'spindrum':'#audio','lauki':'#play','grainbox':'#start','slicer':'#play',
    'picker':'#start','connector':'#audio',
    'funboxes':'#audio','worms':'#audio','crystals':'#play','viruses':'#play',
    'tree':'#play','micworld':'#play','stocksynth':'#play',
}
# Distinct, dark/saturated colours against SoundCrystals' pale green field.
# These are selected with the original colour control, not drawn over the video.
CRYSTAL_COLORS=('#b52d36','#204eb0','#9b399a','#cb861d','#198367','#4b3b76')
CRYSTAL_ANCHORS=((.20,.28),(.48,.22),(.76,.31),(.32,.59),(.60,.54),(.73,.76))
PIXEL_WIDTH,PIXEL_HEIGHT=256,224

def crystal_color_count(frame):
    """Count independently visible crystal colours in a decoded stage frame."""
    palette=[tuple(bytes.fromhex(c[1:])) for c in CRYSTAL_COLORS]
    counts=[0]*len(palette)
    for r,g,b in zip(frame[0::3],frame[1::3],frame[2::3]):
        if max(r,g,b)-min(r,g,b)<35:continue
        distances=[abs(r-x)+abs(g-y)+abs(b-z) for x,y,z in palette]
        i=min(range(len(palette)),key=distances.__getitem__)
        if distances[i]<=85:counts[i]+=1
    return sum(n>=4 for n in counts)

def verify_crystal_capture(raw,stage,viewport):
    """Reject blank/obscured stage pixels, not merely an empty audio track.

    Sample the actual X11 footage twice per second across the whole clip.
    Crop to the real canvas first: coloured selector buttons cannot pass this
    check, and browser calibration errors fail instead of entering the cache.
    """
    if not stage:raise RuntimeError('SoundCrystals stage not visible')
    x,y,w,h=(round(stage[k]) for k in ('x','y','width','height'))
    if min(x,y)<0 or min(w,h)<50 or x+w>viewport[0] or y+h>viewport[1]:
        raise RuntimeError('SoundCrystals stage outside the capture viewport')
    data=sp.check_output(['ffmpeg','-v','error','-i',str(raw),'-an',
        '-vf',f'crop={w}:{h}:{x}:{y}:exact=1,fps=2,scale={PIXEL_WIDTH}:{PIXEL_HEIGHT}:flags=area,format=rgb24',
        '-f','rawvideo','-pix_fmt','rgb24','-threads','1','-'])
    stride=PIXEL_WIDTH*PIXEL_HEIGHT*3
    if len(data)%stride or len(data)<12*stride:
        raise RuntimeError('SoundCrystals capture too short for visual validation')
    for i in range(0,len(data),stride):
        if crystal_color_count(data[i:i+stride])<3:
            raise RuntimeError(f'SoundCrystals stage appears empty/obscured at {i/stride/2:.1f}s; not caching clip.')

def lauki_layout_counts(points):
    """The recovered original has a 28px grid starting at (34,34)."""
    aligned=sum((x-34)%28==0 and (y-34)%28==0 for x,y in points)
    return aligned,len(points)-aligned

SITES={'ixi-home':'https://www.ixi-audio.net/','thor':'https://users.sussex.ac.uk/~thm21/'}

def classic_url(slug):
    base=os.environ.get('IXI_CLASSIC_WEB_ROOT','https://www.ixi-audio.net/classic-web-port/')
    if '://' not in base:
        p=Path(base).expanduser().resolve()
        if (p/'classic-web-port').is_dir():p=p/'classic-web-port'
        return (p/(slug+'.html')).as_uri()
    return base.rstrip('/')+'/'+slug+'.html'

class ClassicsRecorder(WebRecorder):
    app_name='HistoryClassics'
    size=(1280,720)
    windowed_capture=True
    def prepare_page(self):pass

    def record_home(self,dest):
        # The real homepage rendered by Chromium, not an X11 screenshot.
        # A page compositor screenshot cannot contain browser-level ESC UI.
        page=self.page
        response=page.goto(SITES['ixi-home'],wait_until='load',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        site_content(page)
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
            # Use an original recovered display, with a large regular grid,
            # a scattered cluster and ordered small blocks. Never randomise all.
            page.locator('#patterns').select_option('display1')
            page.locator('#loadPattern').click()
            points=page.evaluate("() => visibleBoxes().map(b=>[b.x,b.y])")
            aligned,displaced=lauki_layout_counts(points)
            if min(aligned,displaced)<20:
                raise RuntimeError('Lauki original mixed pattern did not load')
            sample=self.folder/'Mist.wav'
            write_sample(sample,'Mist',4.)
            page.locator('#file').set_input_files(str(sample))
            page.wait_for_function("document.querySelector('#sound')?.value === 'Mist'")
            # Uncover the patterned field while leaving the Object palette.
            page.locator('#pattern .close').click()
            page.locator('#general .close').click()
            # Begin the shot with actual sounding pads in both regions.
            self.lauki_points=self.lauki_candidates()
            for group in self.lauki_points:
                for x,y in group[:2]:
                    page.mouse.click(x,y)
                    page.wait_for_timeout(350)
            page.wait_for_function('() => activeVoices.size >= 4')
        elif slug=='crystals':
            page.wait_for_function('() => running')
            page.locator('#rl').uncheck()
            page.locator('#rc').uncheck()
            canvas=page.locator('#stage');box=canvas.bounding_box()
            if not box:raise RuntimeError('SoundCrystals stage not visible')
            for i,(x,y) in enumerate(CRYSTAL_ANCHORS):
                px,py=box['x']+box['width']*x,box['y']+box['height']*y
                if not page.evaluate('([x,y])=>document.elementFromPoint(x,y)===document.querySelector("#stage")',[px,py]):
                    raise RuntimeError('SoundCrystals anchor obscured by controls')
                page.mouse.click(px,py)
                page.locator('#new').click()
                page.wait_for_function('(n) => objects.length === n',arg=i+1)
                page.locator('#color').fill(CRYSTAL_COLORS[i])
                page.locator('#rot').check()
                sound=page.locator('#sound')
                n=sound.locator('option').count()
                if n:sound.select_option(index=i%n)
                for selector,value in (('#vol',100),('#speed',24+5*i),('#rh',9+3*(i%3)),('#rv',8+3*(i%2))):
                    page.locator(selector).fill(str(value))
                # Read real application state; never inject or draw any crystals.
                page.wait_for_function('([i,c]) => selected === objects[i] && selected.color === c && selected.rot',
                                       arg=[i,CRYSTAL_COLORS[i]])
            page.locator('#deselect').click()
            page.wait_for_function('() => running && objects.length === 6 && voiceSet.size > 0')
            page.wait_for_timeout(800)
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
        elif slug=='slicer':
            page.wait_for_function('() => running && controls.length === 2 && grains.length === 8')
        elif slug=='grainbox':
            page.wait_for_function("document.querySelector('#start')?.textContent === 'stop audio'")

    def lauki_candidates(self):
        page=self.page
        box=page.locator('#stage').bounding_box()
        if not box:raise RuntimeError('Lauki stage not visible')
        # In display1, the scattered cluster and regular grid are both genuine.
        points=page.evaluate("""() => visibleBoxes().filter(b=>hit(b)===b)
            .map(b=>[b.x/W,b.y/H,(b.x-34)%28===0&&(b.y-34)%28===0])""")
        groups=([],[])
        for x,y,aligned in points:
            if not .08<x<.88 or not .10<y<.88:continue
            px,py=box['x']+box['width']*x,box['y']+box['height']*y
            if page.evaluate('([x,y]) => document.elementFromPoint(x,y) === document.querySelector("#stage")',[px,py]):
                groups[0 if aligned else 1].append((px,py))
        if min(map(len,groups))<4:raise RuntimeError('Both Lauki layout regions must be visible')
        # Spread the triggers across each group instead of clicking a row.
        return tuple([group[round(i*(len(group)-1)/5)] for i in range(6)] if len(group)>=6 else group for group in groups)

    def perform_instrument(self,slug,canvas):
        page=self.page
        def drag(a,b):
            page.mouse.move(*a)
            page.mouse.down()
            try:page.mouse.move(*b,steps=25)
            finally:page.mouse.up()
        if slug=='lauki':
            # Leave the grid and the displaced cluster visible throughout,
            # and activate only a few of the voices with deliberate gestures.
            for i in (2,3,4):
                for group in self.lauki_points:
                    if i>=len(group):continue
                    page.mouse.click(*group[i])
                    page.wait_for_timeout(1900)
            page.wait_for_timeout(6000)
        elif slug=='crystals':
            box=canvas.bounding_box()
            if not box:raise RuntimeError('SoundCrystals stage not visible')
            def screen(x,y):return box['x']+box['width']*x,box['y']+box['height']*y
            # Move two of the real visible rotating crystals; the remaining
            # four stay in their own orbits. No generic drags into empty space.
            for i,target in ((0,(.25,.42)),(4,(.56,.69))):
                x,y=page.evaluate('(i) => [objects[i].x,objects[i].y]',i)
                drag(screen(x,y),screen(*target))
                page.wait_for_timeout(7000)
            page.wait_for_timeout(5000)
            page.wait_for_function('() => running && objects.length === 6')
        elif slug=='slicer':
            box=canvas.bounding_box()
            if not box:raise RuntimeError('Slicer stage not visible')
            # The real classic Slicer has two control nodes and eight slices.
            # Drag their actual coordinates, never generic empty-space points.
            for kind,i,dx,dy in (('control',0,65,-48),('grain',7,36,-50),
                                ('control',1,77,65),('grain',2,45,38),
                                ('control',0,-32,45)):
                x,y,w,h=page.evaluate("([kind,i])=>{const p=(kind==='control'?controls:grains)[i];return [p.x,p.y,W,H]}",[kind,i])
                if not page.evaluate("([kind,i,x,y])=>{let h=hit({x,y});return h?.kind===kind&&h.index===i}",[kind,i,x,y]):
                    raise RuntimeError('Slicer node is not the topmost draggable object')
                screen=lambda px,py:(box['x']+box['width']*px/w,box['y']+box['height']*py/h)
                a=screen(x,y);b=screen(x+dx,y+dy)
                if not page.evaluate("([x,y])=>document.elementFromPoint(x,y)===document.querySelector('#stage')",list(a)):
                    raise RuntimeError('Slicer node obscured by a palette')
                drag(a,b)
                page.wait_for_function("([kind,i,x,y])=>{const p=(kind==='control'?controls:grains)[i];return Math.hypot(p.x-x,p.y-y)>15}",arg=[kind,i,x,y])
                page.wait_for_timeout(3400)
            page.wait_for_timeout(3000)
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
        if slug=='crystals':
            verify_crystal_capture(raw,canvas.bounding_box(),self.size)
        if slug in ('crystals','viruses','lauki','slicer'):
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
    prepare_archives(root,slugs)
    slugs=[s for s in slugs if s not in ARCHIVES]
    if not slugs:return
    with tempfile.TemporaryDirectory(prefix='ixi-classics-') as tmp:
        rec=ClassicsRecorder('about:blank',Path(tmp))
        try:
            rec.setup()
            for slug in slugs:
                try:
                    if slug in SITES:rec.record_site(slug,root/classic_clip_name(slug))
                    else:rec.record_clip(slug,root/classic_clip_name(slug))
                except Exception as err:print(f'Classic {slug} skipped: {err}',flush=True)
        finally:rec.cleanup()

def ensure_classics(root):
    from .history_montage import INTRO_SITE,OPENING,PLAN,GAP_PLAN,CLASSIC_CACHE,classic_clip_name
    root=(root/CLASSIC_CACHE).resolve()
    needed={s.split('-',1)[1] for shots in [INTRO_SITE,OPENING,*PLAN.values(),*GAP_PLAN.values()] for s,_,_ in shots if s.startswith(('classic-','site-'))}
    # The supplied still is entirely local, including when browser/online
    # asset capture has been disabled.
    if 'threnoscope' in needed:prepare_threnoscope(root)
    local=prepare_local_ixiquarks(root) if 'ixiquarks' in needed else None
    missing=[s for s in (*CLASSICS,*ARCHIVES,*SITES) if s in needed and not (root/classic_clip_name(s)).is_file() and not (s=='ixiquarks' and local)]
    if not missing or os.environ.get('IXI_CAPTURE_CLASSICS')=='0':return
    prepare_archives(root,missing)
    missing=[s for s in missing if s not in ARCHIVES]
    if not missing:return
    print('Capturing missing or updated history footage (cached locally): '+', '.join(missing),flush=True)
    w,h=ClassicsRecorder.screen_size()
    cmd=['xvfb-run','-a','-s',f'-screen 0 {w}x{h}x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,'-m','engine.history_classics',str(root),*missing]
    try:sp.run(cmd,cwd=ROOT,check=True)
    except (OSError,sp.CalledProcessError) as err:print('Classic capture unavailable: '+str(err),flush=True)

if __name__=='__main__':capture(Path(sys.argv[1]),sys.argv[2:])
