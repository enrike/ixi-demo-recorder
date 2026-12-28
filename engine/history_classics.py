"""Record real classic HTML instruments locally with their actual stereo output."""
from pathlib import Path
import os
import subprocess as sp
import sys
import tempfile
from .web import WebRecorder
from .util import sleep

ROOT=Path(__file__).resolve().parents[1]
# Actual IDs in the classic ports; every interaction goes through their own UI.
CLASSICS={
    'funboxes':'#audio','worms':'#audio','crystals':'#play','viruses':'#play',
    'tree':'#play','micworld':'#play','slicer':'#play','spindrum':'#audio',
    'stocksynth':'#play',
}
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
    def prepare_page(self):pass

    def record_clip(self,slug,dest):
        page=self.page
        response=page.goto(classic_url(slug),wait_until='load',timeout=90000)
        if response is not None and not response.ok:raise RuntimeError('HTTP '+str(response.status))
        canvas=page.locator('#stage')
        canvas.wait_for(state='visible')
        page.wait_for_timeout(1200)
        if not self.window_fills_screen():self.fullscreen();self.settle_fullscreen()
        page.locator(CLASSICS[slug]).click()
        box=canvas.bounding_box()
        if not box:raise RuntimeError('Classic stage not visible')
        # More than the central canvas: retain movable palettes and controls.
        # Record the full genuine browser surface with no toolbar.
        raw=self.folder/(slug+'.mkv')
        self.cap=self.proc('capture-'+slug,'ffmpeg','-hide_banner','-y','-loglevel','warning',
            '-thread_queue_size','512','-f','x11grab','-draw_mouse','1','-framerate','30',
            '-video_size','1280x720','-i',os.environ['DISPLAY']+'+0,0',
            '-thread_queue_size','1024','-f','pulse','-sample_rate','48000','-channels','2',
            '-i',self.sink+'.monitor','-c:v','libx264','-preset','ultrafast','-crf','17',
            '-pix_fmt','yuv420p','-c:a','pcm_s16le',raw)
        try:
            sleep(1)
            if self.cap.poll() is not None:raise RuntimeError('Capture did not start')
            for i,(ax,ay,bx,by) in enumerate(((.30,.35,.55,.47),(.58,.65,.38,.38),(.42,.34,.68,.62),(.66,.44,.47,.70))):
                coordinates=lambda x,y:(box['x']+box['width']*x,box['y']+box['height']*y)
                page.mouse.move(*coordinates(ax,ay))
                page.mouse.down()
                try:page.mouse.move(*coordinates(bx,by),steps=25)
                finally:page.mouse.up()
                page.wait_for_timeout(3000)
            sleep(5)
        finally:self.close_capture()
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
    slugs=[s for s in slugs if s in CLASSICS and not (root/(s+'.mp4')).is_file()]
    if not slugs:return
    with tempfile.TemporaryDirectory(prefix='ixi-classics-') as tmp:
        rec=ClassicsRecorder('about:blank',Path(tmp))
        try:
            rec.setup()
            for slug in slugs:
                try:rec.record_clip(slug,root/(slug+'.mp4'))
                except Exception as err:print(f'Classic {slug} skipped: {err}',flush=True)
        finally:rec.cleanup()

def ensure_classics(root):
    root=(root/'history-classics').resolve()
    missing=[s for s in CLASSICS if not (root/(s+'.mp4')).is_file()]
    if not missing or os.environ.get('IXI_CAPTURE_CLASSICS')=='0':return
    print('Capturing missing classic ports (cached locally for future montages): '+', '.join(missing),flush=True)
    cmd=['xvfb-run','-a','-s','-screen 0 1280x720x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,'-m','engine.history_classics',str(root),*missing]
    try:sp.run(cmd,cwd=ROOT,check=True)
    except (OSError,sp.CalledProcessError) as err:print('Classic capture unavailable: '+str(err),flush=True)

if __name__=='__main__':capture(Path(sys.argv[1]),sys.argv[2:])
