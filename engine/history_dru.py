"""Capture the real DRU residency web page, picture only, in a headless browser."""
from pathlib import Path
import os
import shutil
import tempfile

from .history_bausola import DRU_URL
from .narration import ffmpeg, probe

NAME='dru-residency-navigation-v1.mp4'
FPS=12


def capture_dru(dest, url=DRU_URL):
    """Record real compositor pixels and vertical navigation, never a fake page.

    Capture only the residency webpage; no X11, JACK, Pulse or app recording.
    The cached 32-second source is long enough for an unhurried excerpt.
    """
    from playwright.sync_api import sync_playwright
    dest=Path(dest).resolve();dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.dru-',dir=dest.parent) as tmp:
        tmp=Path(tmp);frames=tmp/'frames';frames.mkdir()
        with sync_playwright() as pw:
            options={'headless':True}
            if not Path(pw.chromium.executable_path).is_file() and (binary:=shutil.which('chromium')):
                options['executable_path']=binary
            browser=pw.chromium.launch(**options)
            try:
                page=browser.new_page(viewport={'width':960,'height':540},device_scale_factor=1)
                page.set_default_timeout(12000)
                response=page.goto(url,wait_until='domcontentloaded',timeout=30000)
                if response is not None and not response.ok:raise ValueError(f'DRU page HTTP {response.status}')
                # Reject error pages, parked domains, or unrelated material.
                text=page.get_by_text('The Residency Programme started on 1 October 2002',exact=False).first
                photo=page.locator('img[alt="ixi-live"], img[src*="ixi_live"]').first
                text.wait_for(state='visible');photo.wait_for(state='visible')
                page.wait_for_function('''() => {const e=document.querySelector('img[alt="ixi-live"],img[src*="ixi_live"]');return e && e.complete && e.naturalWidth>0}''')
                # Browser-like magnification, not a reconstruction of the site.
                page.evaluate('''() => {const w=Math.max(document.querySelector('body > table')?.getBoundingClientRect().width || document.body.scrollWidth,600); document.documentElement.style.zoom=String(Math.min(1.45,960/w)); window.scrollTo(0,0);}''')
                page.wait_for_timeout(300)
                positions=page.evaluate('''() => {const e=document.querySelector('img[alt="ixi-live"],img[src*="ixi_live"]');const max=Math.max(0,document.documentElement.scrollHeight-innerHeight);return {max, target:Math.max(0,Math.min(max,e.getBoundingClientRect().top+scrollY-innerHeight*.30))};}''')
                if positions['target']<30:
                    # Enlarge only the actual rendered page until its archival
                    # illustrations and text can be navigated vertically.
                    page.evaluate("() => {document.documentElement.style.zoom='1.5';window.scrollTo(0,0)}")
                    positions=page.evaluate('''() => {const e=document.querySelector('img[alt="ixi-live"],img[src*="ixi_live"]');const max=Math.max(0,document.documentElement.scrollHeight-innerHeight);return {max,target:Math.max(0,Math.min(max,e.getBoundingClientRect().top+scrollY-innerHeight*.30))};}''')
                target=positions['target']
                if target<10:raise ValueError('The DRU residency page has no usable scrolling region.')
                # Actual browser scroll positions. Capture at deterministic
                # intervals rather than recording blank network-loading frames.
                index=0
                def frame(y):
                    nonlocal index
                    page.evaluate('(y)=>window.scrollTo(0,y)',y)
                    page.screenshot(path=str(frames/f'{index:04d}.png'),animations='disabled')
                    index+=1
                def hold(seconds):
                    nonlocal index
                    last=frames/f'{index-1:04d}.png'
                    for _ in range(round(seconds*FPS)):
                        os.link(last,frames/f'{index:04d}.png');index+=1
                def scroll(a,b,seconds):
                    n=round(seconds*FPS)
                    for i in range(1,n+1):
                        t=i/n;t=t*t*(3-2*t)
                        frame(a+(b-a)*t)
                frame(0);hold(3.5);scroll(0,target,3.0);hold(11.5)
                back=max(0,target*.35);scroll(target,back,2.0);hold(11.9)
            finally:browser.close()
        candidate=tmp/'capture.mp4'
        ffmpeg('-y','-framerate',FPS,'-i',frames/'%04d.png','-an',
               '-vf','scale=1920:1080:flags=lanczos,setsar=1,fps=30',
               '-c:v','libx264','-preset','veryfast','-crf','18','-threads','3','-pix_fmt','yuv420p',candidate)
        streams=probe(candidate)['streams']
        if len(streams)!=1 or streams[0]['codec_type']!='video' or int(streams[0]['nb_frames'])<30*30:
            raise ValueError('DRU capture is incomplete.')
        candidate.replace(dest)
    return dest


def ensure_dru(cache):
    """Capture only the website once, even when classic app capture is disabled."""
    dest=Path(cache)/NAME
    if dest.is_file():return dest
    print('Capturing the actual DRU residency website (no application recording)…',flush=True)
    try:return capture_dru(dest)
    except Exception as exc:
        print(f'DRU archive navigation unavailable: {exc}',flush=True)
        return None
