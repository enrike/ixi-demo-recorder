#!/usr/bin/env python3
"""Local launcher for ixi audio's native and web demo profiles."""
from __future__ import annotations
import argparse, ast, importlib, inspect, json, os, shutil, subprocess, sys, tempfile, textwrap
from datetime import datetime
from urllib.parse import urlparse, unquote
from pathlib import Path
from engine.captions import INTRO, LANGUAGES, write_captions, read_srt, write_fixed_english, hybrid_from_clean, localized_cues

from engine.audio import normalize_existing
from engine.binaries import resolve_binary
from engine.recorder import Recorder, finalize_cues
from prepare_publication import prepare as prepare_publication

ROOT=Path(__file__).resolve().parent
PROFILES={'lauki':('apps.lauki_current','LaukiRecorder'), 'slicer':('apps.slicer_current','SlicerRecorder'), 'spindrum':('apps.spindrum_v03','SpinDrumRecorder'), 'stocksynth':('apps.stocksynth_current','StockSynthRecorder'), 'grainbox':('apps.grainbox_current','GrainBoxRecorder'), 'clinamen':('apps.clinamen_native','ClinamenRecorder')}
WEB_PROFILES={'fishtank':('apps.fishtank','FishTankRecorder'),'txalaparta':('apps.txalaparta','TxalapartaRecorder'),'ixilang':('apps.ixilang','IxiLangRecorder')}
NATIVE_PROFILES=tuple(PROFILES)
BATCH_PROFILES={'all':NATIVE_PROFILES,'all-web':tuple(WEB_PROFILES)}
WEB_PROFILES['ixi-history']=('apps.ixi_history','IxiHistoryRecorder')
WEB_PROFILES['fishtank-ambient']=('apps.fishtank_ambient','FishTankAmbientRecorder')
WEB_PROFILES['circles']=('apps.circles','CirclesRecorder')
WEB_PROFILES['clinamen-web']=('apps.clinamen','ClinamenRecorder')
PROFILES.update(WEB_PROFILES)
# Explicit compatibility profile: never included in the all batch.
PROFILES['spindrum-v02']=('apps.spindrum','SpinDrumRecorder')
PROFILES['lauki-v032']=('apps.lauki','LaukiRecorder')
PROFILES['slicer-v041']=('apps.slicer','SlicerRecorder')
PROFILES['stocksynth-v021']=('apps.stocksynth','StockSynthRecorder')
PROFILES['grainbox-v01']=('apps.grainbox','GrainBoxRecorder')


VERTICAL_PROFILES=(*NATIVE_PROFILES,'fishtank','txalaparta','ixilang','clinamen-web','stocksynth-v021')


def profile(name,vertical=False):
    if vertical:
        mod=importlib.import_module('apps.vertical')
        return mod,mod.PROFILES[name]
    module,class_name=PROFILES[name]
    mod=importlib.import_module(module)
    return mod,getattr(mod,class_name)


def scene_messages(mod,cls):
    tree=ast.parse(textwrap.dedent(inspect.getsource(cls.perform)))
    calls=sorted((n for n in ast.walk(tree) if isinstance(n,ast.Call)
                  and isinstance(n.func,ast.Attribute) and n.func.attr=='begin'),
                 key=lambda n:(n.lineno,n.col_offset))
    messages=[getattr(cls,'intro_caption',INTRO)]
    for n in calls:
        arg=n.args[1]
        messages.append(arg.value if isinstance(arg,ast.Constant) else getattr(mod,arg.id))
    return messages


def test_one(name,vertical=False):
    mod,cls=profile(name,vertical)
    with tempfile.TemporaryDirectory(prefix='ixi-test-') as tmp:
        folder=Path(tmp);profile(name)[0].self_test(folder)
        if getattr(cls,'audio_only',False):
            print(f'{cls.app_name}: offline sparse soundtrack settings passed.')
            return
        # Ensure every actual scene message has all three translations.
        messages=scene_messages(mod,cls)
        # Regression test: the closing cue starts with identical endpoints.
        timing=[[0,6,INTRO],[6,6,messages[-1]]]
        finalize_cues(timing,15)
        assert timing[-1]==[6,15,messages[-1]]
        for msg in messages:
            assert len(cls.translations[msg])==3 and all(cls.translations[msg])
        cues=[[i*6,(i+1)*6,msg] for i,msg in enumerate(messages)]
        prefix=cls.app_name+'-demo'
        write_captions(cues,folder,prefix,cls.translations)
        base=read_srt(folder/(prefix+'-en.srt'));assert base==cues
        for lang in LANGUAGES:
            track=read_srt(folder/f'{prefix}-{lang}.srt')
            assert [x[:2] for x in track]==[x[:2] for x in cues]
        language=getattr(cls,'baked_language','en')
        baked=localized_cues(base,cls.translations,language)
        assert baked==read_srt(folder/f'{prefix}-{language}.srt')
        if vertical:
            from engine.vertical import write_vertical_ass, write_vertical_demo_ass
            from engine.stills import validate_plan
            validate_plan(cls.still_plan,cues)
            if getattr(cls,'vertical_captions',False):write_vertical_demo_ass(baked,folder)
            else:write_vertical_ass(baked,folder,cls.app_name,getattr(cls,'social_url','www.ixi-audio.net'))
            ass=(folder/'vertical.ass').read_text(encoding='utf-8')
            assert 'PlayResX: 1080' in ass and 'PlayResY: 1920' in ass
        else:
            from engine.captions import closing_url_cues, END_URL
            write_fixed_english(closing_url_cues(cues[-1][1]),folder)
            ass=(folder/'fixed-en.ass').read_text(encoding='utf-8')
            assert END_URL in ass and sum(line.startswith('Dialogue:') for line in ass.splitlines())==1
            assert all(text.replace(chr(10),chr(92)+'N') not in ass for _,_,text in baked)
        if vertical and getattr(cls,'vertical_captions',False):
            assert language=='eu'
            assert len([line for line in ass.splitlines() if line.startswith('Dialogue:')])==len(cues)
            assert all(text.replace(chr(10),chr(92)+'N') in ass for _,_,text in baked)
            assert cls.size[0]*1800==cls.size[1]*1080
        elif vertical:
            assert cls.app_name in ass and getattr(cls,'social_url','www.ixi-audio.net') in ass
            assert len([line for line in ass.splitlines() if line.startswith('Dialogue:')])==3
            # The internal scene timing is retained, but explanatory subtitles
            # must never be embedded in the social edit.
            assert all(msg not in ass for msg in messages[:-1])
            assert (folder/'ixi-logo.gif').read_bytes().startswith(b'GIF89a')
        else:
            assert language==('eu' if name=='txalaparta' else 'en')
            if name not in WEB_PROFILES:assert any('VST3' in msg for msg in messages)
    print(f'{cls.app_name} {cls.version}: offline scene, samples, layout and '+('social branding/diagnostic cue' if vertical else 'four-caption')+' tests passed.')


def binary_for(name, user_path):
    if name in ('shell','wiresampler'):
        names=('WireSampler','WIRESAMPLER','Wiresampler','wiresampler','Wire Sampler')
        env=os.environ.get('IXI_WIRESAMPLER_BIN')
        cfg=ROOT/'config.local.json'
        settings=json.loads(cfg.read_text()) if cfg.exists() and not (user_path or env) else {}
        explicit=user_path or env or settings.get('wiresampler')
        if explicit:return resolve_binary(explicit,names,'wiresampler')
        for legacy in (os.environ.get('IXI_SHELL_BIN'),settings.get('shell')):
            if not legacy:continue
            path=Path(legacy).expanduser().resolve()
            if path.is_file() and path.name not in names:continue
            try:
                result=resolve_binary(path,names,'wiresampler')
                if result.is_file() and os.access(result,os.X_OK):return result
            except ValueError:pass
        return resolve_binary(settings.get('apps_root') or ROOT/'executables'/'WireSampler',names,'wiresampler')
    app_name=profile(name)[1].app_name
    env=os.environ.get('IXI_'+name.upper().replace('-','_')+'_BIN')
    cfg=ROOT/'config.local.json'
    settings=json.loads(cfg.read_text()) if cfg.exists() and not (user_path or env) else {}
    value=user_path or env or settings.get(name) or settings.get('apps_root')
    return resolve_binary(value or ROOT/'executables'/app_name, app_name, name)


def web_url_for(name, user_url):
    value=user_url or os.environ.get('IXI_'+name.upper()+'_URL')
    cfg=ROOT/'config.local.json'
    if not value and cfg.exists():value=json.loads(cfg.read_text()).get(name)
    if name=='clinamen-web' and not value:value=os.environ.get('IXI_CLINAMEN_URL')
    if name=='clinamen-web' and not value and cfg.exists():
        old=json.loads(cfg.read_text()).get('clinamen')
        if old and (urlparse(old).scheme in ('http','https','file') or Path(old).suffix.lower() in ('.html','.htm')):value=old
    if name in ('circles','clinamen-web'):
        app_name=profile(name)[1].app_name
        if not value:
            candidates=[ROOT.parent/n/'web'/'index.html' for n in (app_name,name)]
            value=next((str(p) for p in candidates if p.is_file()),None)
            if not value:raise ValueError(f'{app_name}: supply the path to {app_name}/web/index.html or set IXI_{name.upper()}_URL.')
        parsed=urlparse(value)
        if parsed.scheme not in ('http','https'):
            if parsed.scheme=='file' and parsed.netloc in ('','localhost'):
                value=unquote(parsed.path)
            elif parsed.scheme:
                raise ValueError(f'Invalid {app_name} path or URL: {value}')
            path=Path(value).expanduser().resolve()
            if not path.is_file() or path.suffix.lower() not in ('.html','.htm'):
                raise ValueError(f'{app_name} HTML file not found: {path}')
            return path.as_uri()
    value=value or profile(name)[1].url
    parsed=urlparse(value)
    if parsed.scheme not in ('http','https') or not parsed.hostname:
        raise ValueError(f'Invalid web app URL: {value}')
    return value


def web_dependencies():
    missing=[cmd for cmd in ('xvfb-run','dbus-run-session','xauth','xdotool','xwininfo','xsetroot','xset','openbox','pactl','ffmpeg','ffprobe','import') if not shutil.which(cmd)]
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            if not Path(pw.chromium.executable_path).is_file():missing.append('Playwright Chromium (python -m playwright install chromium)')
    except ImportError:missing.append('Python playwright (see README)')
    if missing:raise RuntimeError('Missing web dependencies: '+', '.join(missing))


def record_all(output_root=None, names=NATIVE_PROFILES, vertical=False, history_clip=False):
    """Run only the selected batch profiles in independent sessions."""
    results=[]
    for name in names:
        try:
            binary=web_url_for(name,None) if name in WEB_PROFILES else binary_for(name,None)
        except (OSError,ValueError,TypeError) as err:
            print(f'[{name}] Configuration error: {err}',flush=True)
            results.append((name,'FAILED',str(err)));continue
        if name in WEB_PROFILES:
            try:web_dependencies()
            except RuntimeError as err:
                print(f'[{name}] Skipped: {err}',flush=True)
                results.append((name,'SKIPPED',str(err)));continue
        elif name=='clinamen' and binary.suffix.lower() in ('.html','.htm'):
            print(f'[{name}] Skipped: set the native standalone path in config.local.json (HTML belongs to clinamen-web).',flush=True)
            results.append((name,'SKIPPED',str(binary)));continue
        elif not binary.is_file() or not os.access(binary,os.X_OK):
            print(f'[{name}] Skipped: executable not found or not executable: {binary}',flush=True)
            results.append((name,'SKIPPED',str(binary)));continue
        folder=(output_root or (ROOT/'outputs'/'vertical' if vertical else ROOT/'outputs'))/name/datetime.now().strftime('%Y%m%d-%H%M%S')
        folder=folder.expanduser().resolve()
        print(f'\n=== Recording {name} ===',flush=True)
        cmd=[sys.executable,str(Path(__file__).resolve()),name,str(binary),'--output',str(folder)]
        if history_clip:cmd.append('--history-clip')
        elif vertical:cmd.append('--vertical')
        try:
            code=subprocess.run(cmd).returncode
        except OSError as err:
            print(f'[{name}] Failed to launch: {err}',flush=True)
            results.append((name,'FAILED',str(err)));continue
        results.append((name,'OK' if code==0 else f'FAILED ({code})',str(folder)))
    print('\n=== Batch summary ===',flush=True)
    for name,status,detail in results:print(f'{name:12} {status:12} {detail}',flush=True)
    return 0 if any(status=='OK' for _,status,_ in results) and all(status in ('OK','SKIPPED') for _,status,_ in results) else 1


def history_soundtrack(user_path):
    # No automatic FishTank bed or inherited environment soundtrack. Only an
    # explicitly requested local file opts back into background music.
    if user_path is None:return None
    path=Path(user_path).expanduser().resolve()
    if path.is_file():return path
    raise ValueError(f'Soundtrack not found: {path}')


def recover_recording(name, requested, vertical=False, soundtrack=None):
    """Finish an already completed capture using its exact saved subtitle timings."""
    mod,cls=profile(name,vertical)
    if getattr(cls,'audio_only',False):
        raise ValueError('This profile does not produce a subtitled video.')
    if requested=='latest':
        paths=list(((ROOT/'outputs'/'vertical' if vertical else ROOT/'outputs')/name).glob('*/diagnostics/partial-capture.mkv'))
        if not paths:raise ValueError('No saved partial capture found for '+name)
        folder=max(paths,key=lambda p:p.stat().st_mtime).parent.parent
    else:
        folder=Path(requested).expanduser().resolve()
        if folder.is_file() and folder.name=='partial-capture.mkv':
            folder=folder.parent.parent
    diag=folder/'diagnostics';raw=diag/'partial-capture.mkv'
    prefix=cls.app_name+('-vertical' if vertical else '-demo')
    if not raw.is_file():raise ValueError('Saved capture not found: '+str(raw))
    if (folder/(prefix+('.mp4' if vertical else '-hybrid.mp4'))).exists():
        raise ValueError('A finished video already exists; refusing to overwrite it.')
    error=diag/'error.txt'
    error_text=error.read_text(errors='replace') if error.is_file() else ''
    messages=scene_messages(mod,cls)
    if 'in finish' not in error_text:
        if name!='ixi-history' or vertical:
            raise ValueError('Capture did not reach the final rendering phase; refusing to treat it as complete.')
        from engine.history_recovery import recover_late_history
        raw,cues=recover_late_history(raw,diag,prefix,messages,error_text)
    else:
        captions=diag/(prefix+'-en.srt')
        if not captions.is_file():captions=folder/(prefix+'-en.srt')
        if not captions.is_file():
            raise ValueError('The recorded subtitle timings are missing. Keep the partial capture and its diagnostics.')
        cues=read_srt(captions)
    if name=='ixi-history' and len(cues)==21 and len(messages)==22:
        from apps.ixi_history import C02B
        if messages[2]==C02B:messages=messages[:2]+messages[3:]
    if [c[2] for c in cues]!=messages:
        raise ValueError('Saved captions do not match all current demo scenes; no incomplete video will be marked finished.')
    # Bypass the GUI/audio setup entirely; reuse just the common rendering
    # path and its original stereo/loudness/subtitle/outro validation.
    rec=cls.__new__(cls)
    rec.folder=folder;rec.diagnostic=diag;rec.raw=raw
    rec.prefix=prefix;rec.cues=cues;rec.cap=None
    print('Recovering completed capture:',raw,flush=True)
    if name=='ixi-history':
        from engine.history_policy import read_history_policy, write_history_policy
        if not read_history_policy(diag):
            raise ValueError('This older capture may show the desktop Txalaparta app. Record one new history master.')
        sound=history_soundtrack(soundtrack)
        rec.soundtrack=sound
        write_history_policy(diag,sound)
        if sound is not None:
            from engine.history_soundtrack import attach_history_soundtrack
            with tempfile.TemporaryDirectory(prefix='ixi-history-recover-',dir=diag) as tmp:
                rec.raw=Path(tmp)/'capture-with-soundtrack.mkv'
                attach_history_soundtrack(raw,sound,rec.raw,diag)
                rec.description+='\nSoundtrack: '+sound.name+' (explicit local audio).\n'
                Recorder.finish(rec,keep_raw=True)
        else:
            rec.description+='\nAudio: English narration and real instrument sounds; no background soundtrack.\n'
            Recorder.finish(rec,keep_raw=True)
    else:Recorder.finish(rec,keep_raw=True)
    print('Original recording retained:',diag/'partial-capture.mkv',flush=True)
    if not vertical:prepare_publication(name,folder)


def stills_from_finished(name,requested):
    """Reuse an existing full-screen social video without recording again."""
    from engine.stills import export_stills
    mod,cls=profile(name,True)
    if requested=='latest':
        paths=list((ROOT/'outputs'/'vertical'/name).glob('*/'+cls.app_name+'-vertical.mp4'))
        if not paths:raise ValueError('No completed vertical recording found for '+name)
        source=max(paths,key=lambda p:p.stat().st_mtime)
    else:source=Path(requested).expanduser().resolve()
    if not source.is_file():raise ValueError('Video not found: '+str(source))
    folder=source.parent;diag=folder/'diagnostics'
    if (folder/'instagram-stills').exists():raise ValueError('Instagram images already exist; refusing to overwrite them.')
    timing=diag/(cls.app_name+'-vertical-en.srt')
    if not timing.is_file():raise ValueError('Expected a current no-subtitle vertical video with its diagnostic cue track.')
    cues=read_srt(timing)
    if [c[2] for c in cues]!=scene_messages(mod,cls):
        raise ValueError('Video cue track does not match the current portrait script.')
    export_stills(source,folder,diag,cues,cls.still_plan,cls.app_name,rendered=True,rendered_band=120 if getattr(cls,'vertical_captions',False) else 0)


def upgrade_finished_layout(name, requested='latest'):
    """Convert an old completed landscape run without starting an instrument."""
    from engine.overlay_preview import upgrade_layout
    mod,cls=profile(name)
    if getattr(cls,'audio_only',False):raise ValueError('This profile does not produce video.')
    base=ROOT/'outputs'/name
    if requested=='latest':
        paths=list(base.glob('*/'+cls.app_name+'-demo-hybrid.mp4'))
        if not paths:
            print(f'[{name}] Skipped: no completed landscape recording.',flush=True)
            return
        source=max(paths,key=lambda p:p.stat().st_mtime)
        if (source.parent/'diagnostics'/'landscape-layout.json').is_file():
            print(f'[{name}] Already uses the new layout: {source}',flush=True)
            return
    else:source=Path(requested).expanduser().resolve()
    if source.name!=cls.app_name+'-demo-hybrid.mp4':
        raise ValueError('The selected video does not belong to '+cls.app_name)
    destination=base/datetime.now().strftime('%Y%m%d-%H%M%S-upgraded')
    result=upgrade_layout(source,destination,getattr(cls,'baked_language','en'),getattr(cls,'thumbnail_caption',None))
    prepare_publication(name,result)
    return result


def main():
    if len(sys.argv)>1 and sys.argv[1] in ('shell','wiresampler'):
        from engine.shell_demo import main as shell_demo_main
        shell_demo_main(sys.argv[2:],binary_for)
        return
    if len(sys.argv)>1 and sys.argv[1] in ('lauki-tutorial','slicer-tutorial','spindrum-tutorial','stocksynth-tutorial','grainbox-tutorial','clinamen-tutorial','shell-tutorial','wiresampler-tutorial'):
        from engine.instrument_tutorial import main as instrument_tutorial_main
        instrument_tutorial_main(sys.argv[2:],binary_for,'wiresampler' if sys.argv[1]=='shell-tutorial' else sys.argv[1].removesuffix('-tutorial'))
        return
    if len(sys.argv)>1 and sys.argv[1]=='ixi-tutorial':
        from engine.tutorial import main as tutorial_main
        tutorial_main(sys.argv[2:],binary_for)
        return
    p=argparse.ArgumentParser(description=__doc__,epilog="For the native general tutorial: ./record-demo.sh ixi-tutorial --help")
    p.add_argument('app',nargs='?',choices=tuple(PROFILES)+tuple(BATCH_PROFILES))
    p.add_argument('binary',nargs='?',help='Path to the released native standalone, or URL for a web profile (Circles and clinamen-web also accept a local HTML file)')
    p.add_argument('--output',type=Path)
    overlays=p.add_mutually_exclusive_group()
    overlays.add_argument('--binary-status',action='store_true',help='Resolve configured native executables without recording (all by default)')
    overlays.add_argument('--audio-status',action='store_true',help='Check which ixi-history demo recordings have clean app audio without rendering')
    overlays.add_argument('--refresh-audio',action='store_true',help='Record short clean performances for only missing history instruments')
    overlays.add_argument('--history-clip',action='store_true',help='Record one short un-narrated full-interface performance for history, without rendering a social video')
    overlays.add_argument('--montage',nargs='?',const='latest',help='Add real app cutaways to an existing narrated ixi-history without recording again')
    overlays.add_argument('--no-voiceover',nargs='?',const='latest',help='Re-use a finished Txalaparta video with its original instrument-only stereo sound')
    overlays.add_argument('--upgrade-layout',nargs='?',const='latest',help='Convert an older band-layout video into a new full-height upload-ready run; supports all and all-web')
    overlays.add_argument('--overlay-separated',nargs='?',const='latest',help='Test permanent primary subtitles higher up, with room below for player translations')
    overlays.add_argument('--overlay-selectable',nargs='?',const='latest',help='Test a full-height picture with four selectable subtitle tracks and no permanent text')
    overlays.add_argument('--overlay-preview',nargs='?',const='latest',help='Test a full-height landscape picture with subtitles over it, from an existing finished hybrid MP4')
    p.add_argument('--stills-from',nargs='?',const='latest',help='Extract Instagram photos from a finished full-screen portrait MP4; defaults to latest run')
    p.add_argument('--vertical',action='store_true',help='Short portrait performance (1080x1920), for Reels and Shorts')
    p.add_argument('--soundtrack',type=Path,help='Explicit opt-in local soundtrack for ixi-history (default: no background music)')
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--hybrid-from',type=Path,help='Convert an earlier clean demo; original audio and SRTs are preserved')
    p.add_argument('--normalize-video',type=Path,help='Normalize an existing finished MP4 without re-encoding its video')
    p.add_argument('--recover',nargs='?',const='latest',help='Finish a saved complete capture after a rendering error; use latest or a run directory')
    p.add_argument('--internal',action='store_true',help=argparse.SUPPRESS)
    a=p.parse_args()
    if a.binary_status:
        if (a.app and a.app not in NATIVE_PROFILES and a.app not in
                ('all','spindrum-v02','lauki-v032','slicer-v041','stocksynth-v021','grainbox-v01')):
            p.error('--binary-status is for native instruments.')
        if a.binary and a.app in (None,'all'):
            p.error('Specify an application when supplying a path.')
        failed=False
        for name in NATIVE_PROFILES if a.app in (None,'all') else (a.app,):
            try:
                binary=binary_for(name,a.binary)
                if not binary.is_file() or not os.access(binary,os.X_OK):
                    raise ValueError(f'Executable not found or not executable: {binary}')
                print(f'{name:12} OK       {binary}')
            except (OSError,ValueError,TypeError) as err:
                failed=True
                print(f'{name:12} MISSING  {err}')
        sys.exit(int(failed))
    if a.no_voiceover is not None:
        if a.app!='txalaparta' or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use txalaparta --no-voiceover [latest or original run directory].')
        try:
            from engine.txalaparta_no_voice import convert
            folder=convert(ROOT/'outputs',a.no_voiceover)
            prepare_publication(a.app,folder)
        except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as err:p.error(str(err))
        return
    if a.refresh_audio:
        if a.app!='ixi-history' or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use ixi-history --refresh-audio without other options.')
        from engine.history_montage import history_audio_status,demos_root
        root=demos_root()
        missing=history_audio_status(root)
        if missing:
            record_all(root/'history-clips',missing,history_clip=True)
            if history_audio_status(root):sys.exit(1)
        return
    if a.history_clip:
        if a.app not in NATIVE_PROFILES+tuple(BATCH_PROFILES['all-web']) or a.vertical or a.soundtrack or a.recover is not None or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use APP --history-clip [standalone path or URL] for a current native/web instrument.')
        a.vertical=True  # reuse short performance gestures, no TTS or portrait encoder
    if a.audio_status:
        if a.app!='ixi-history' or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use ixi-history --audio-status without other options.')
        from engine.history_montage import history_audio_status
        history_audio_status()
        return
    if a.montage is not None:
        if a.app!='ixi-history' or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use ixi-history --montage [latest or original history MP4].')
        try:
            from engine.history_montage import edit_existing
            video=edit_existing(a.montage)
            prepare_publication(a.app,video.parent)
        except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:p.error(str(err))
        return
    if a.upgrade_layout is not None:
        if a.app is None or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use APP --upgrade-layout [latest or original hybrid MP4], without other options.')
        if a.app in BATCH_PROFILES and a.upgrade_layout!='latest':p.error('Batch layout upgrade only accepts latest.')
        failures=[]
        for name in BATCH_PROFILES.get(a.app,(a.app,)):
            try:upgrade_finished_layout(name,a.upgrade_layout)
            except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:
                print(f'[{name}] Conversion failed: {err}',file=sys.stderr,flush=True);failures.append(name)
        if failures:sys.exit(1)
        return
    if any(v is not None for v in (a.overlay_preview,a.overlay_selectable,a.overlay_separated)):
        selectable=a.overlay_selectable is not None
        separated=a.overlay_separated is not None
        requested=next(v for v in (a.overlay_preview,a.overlay_selectable,a.overlay_separated) if v is not None)
        if a.app not in PROFILES or a.binary or a.vertical or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video or a.stills_from is not None:
            p.error('Use APP --overlay-preview, --overlay-selectable or --overlay-separated [latest or original hybrid MP4] without other options.')
        try:
            from engine.overlay_preview import overlay_preview
            mod,cls=profile(a.app)
            if requested=='latest':
                paths=list((ROOT/'outputs'/a.app).glob('*/'+cls.app_name+'-demo-hybrid.mp4'))
                if not paths:raise ValueError('No completed horizontal recording found for '+a.app)
                source=max(paths,key=lambda path:path.stat().st_mtime)
            else:source=Path(requested)
            overlay_preview(source,getattr(cls,'baked_language','en'),selectable=selectable,separated=separated)
        except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:p.error(str(err))
        return
    if a.stills_from is not None:
        if a.app not in VERTICAL_PROFILES or a.binary or a.output or a.soundtrack or a.recover is not None or a.internal or a.self_test or a.hybrid_from or a.normalize_video:
            p.error('Use APP --stills-from [latest or finished MP4] without other options.')
        try:stills_from_finished(a.app,a.stills_from)
        except (ValueError,OSError) as err:p.error(str(err))
        return
    if a.vertical:
        if a.app is not None and a.app not in VERTICAL_PROFILES and a.app not in BATCH_PROFILES:
            p.error('--vertical is available for '+', '.join(VERTICAL_PROFILES)+', all, all-web')
        if a.soundtrack or a.hybrid_from or a.normalize_video:
            p.error('--vertical records a new short performance; incompatible with soundtrack and conversion options')
    if a.recover is not None:
        if a.app not in PROFILES or a.binary or a.output or (a.soundtrack and a.app!='ixi-history') or a.internal or a.self_test or a.hybrid_from or a.normalize_video:
            p.error('Use APP --recover [run directory]; ixi-history also accepts --soundtrack.')
        try:recover_recording(a.app,a.recover,a.vertical,a.soundtrack)
        except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:p.error(str(err))
        return
    if a.soundtrack and a.app!='ixi-history':p.error('--soundtrack is only for ixi-history')
    if a.self_test:
        for name in ((VERTICAL_PROFILES if a.vertical else PROFILES) if a.app is None else BATCH_PROFILES.get(a.app,(a.app,))):test_one(name,a.vertical)
        print('No live GUI or audio capture was included in these offline tests.');return
    if a.hybrid_from:hybrid_from_clean(a.hybrid_from);return
    if a.normalize_video:normalize_existing(a.normalize_video);return
    if a.app in BATCH_PROFILES:
        if a.binary or a.internal:p.error('For batch recording, use config.local.json; do not supply a single path or URL.')
        sys.exit(record_all(a.output,BATCH_PROFILES[a.app],a.vertical))
    if not a.app:p.error('Choose an application: '+', '.join(PROFILES)+', all, all-web')
    mod,cls=profile(a.app,a.vertical);web=a.app in WEB_PROFILES
    if a.history_clip and web and a.app!='txalaparta':
        # Reuse short gestures in the ordinary full desktop viewport, not
        # the smaller social framing. No portrait renderer is ever invoked.
        cls=type(cls.__name__+'History',(cls,),{'size':profile(a.app)[1].size})
    try:bin=web_url_for(a.app,a.binary) if web else binary_for(a.app,a.binary)
    except (ValueError,TypeError) as err:p.error(str(err))
    if a.app=='clinamen' and bin.suffix.lower() in ('.html','.htm'):
        p.error('Clinamen now requires the native standalone executable. For HTML use clinamen-web instead.')
    if not web and (not bin.is_file() or not os.access(bin,os.X_OK)):
        p.error(f'Executable not found: {bin}. Supply the path to {cls.app_name} {cls.version} standalone or configure config.local.json.')
    from engine.history_montage import demos_root
    output_base=demos_root()/'history-clips' if a.history_clip else ROOT/'outputs'/'vertical' if a.vertical else ROOT/'outputs'
    folder=(a.output or output_base/a.app/datetime.now().strftime('%Y%m%d-%H%M%S')).expanduser().resolve()
    soundtrack=None
    if a.app=='ixi-history':
        try:soundtrack=history_soundtrack(a.soundtrack)
        except (ValueError,OSError,subprocess.CalledProcessError) as err:p.error(str(err))
    if a.internal:
        rec=cls(bin,folder,soundtrack) if soundtrack else cls(bin,folder)
        rec.history_clip=a.history_clip
        if not a.vertical and not getattr(cls,'audio_only',False) and cls.voiceover:rec.narration_messages=scene_messages(mod,cls)
        rec.run()
        if not a.vertical and not getattr(cls,'audio_only',False):
            try:prepare_publication(a.app,folder)
            except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as err:
                p.error(f'Render retained at {folder}; publication package not updated: {err}')
        return
    if web:
        try:web_dependencies()
        except RuntimeError as err:p.error(str(err))
    for cmd in (() if web else ('xvfb-run','dbus-run-session','xauth','xdotool','xwininfo','xsetroot','xset','openbox','zenity','jackd','jack_lsp','jack_connect','ffmpeg','ffprobe','import')):
        if not shutil.which(cmd):p.error('Missing command: '+cmd+' (see README)')
    if folder.exists() and any(folder.iterdir()):
        p.error(f'Output directory is not empty: {folder}. Choose a new directory.')
    test_one(a.app,a.vertical)
    if a.app=='ixi-history':
        from engine.history_classics import ensure_classics
        from engine.history_montage import demos_root
        ensure_classics(demos_root())
    print(f'Capturing {cls.app_name} {cls.version} into {folder}',flush=True)
    # Start D-Bus after Xvfb has set DISPLAY; keep the real desktop untouched.
    w,h=cls.screen_size() if web else (1800,1040)
    cmd=['xvfb-run','-a','-s',f'-screen 0 {w}x{h}x24 -nolisten tcp',
         'dbus-run-session','--','env','-u','WAYLAND_DISPLAY','GDK_BACKEND=x11','GTK_USE_PORTAL=0',
         sys.executable,str(Path(__file__).resolve()),a.app,str(bin),'--output',str(folder),'--internal']
    if a.history_clip:cmd.append('--history-clip')
    elif a.vertical:cmd.append('--vertical')
    if soundtrack:cmd+=['--soundtrack',str(soundtrack)]
    os.execvp(cmd[0],cmd)


if __name__=='__main__':main()
