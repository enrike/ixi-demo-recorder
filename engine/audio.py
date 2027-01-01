"""Linear two-pass programme loudness normalization for real stereo recordings."""
from __future__ import annotations
import json, math, re, subprocess as sp, tempfile
from pathlib import Path
from .util import run, output

TARGET_LUFS=-16.0
MAX_TRUE_PEAK=-1.0
# AAC can create new intersample peaks; leave one extra dB before encoding.
PRE_ENCODE_PEAK=-2.0
MAX_BOOST=24.0

def measure_loudness(path, prefilter=None):
    """Measure integrated LUFS and true peak without applying any processed audio."""
    filt=','.join(x for x in (prefilter,'loudnorm=I=-16:TP=-1:LRA=50:print_format=json') if x)
    result=sp.run(['ffmpeg','-nostdin','-hide_banner','-nostats','-i',str(path),'-map','0:a:0',
                   '-vn','-sn','-dn','-af',filt,'-f','null','-'],
                  capture_output=True,text=True,check=True)
    matches=re.findall(r'\{[^{}]*"input_i"[^{}]*\}',result.stderr,re.S)
    if not matches:raise RuntimeError('FFmpeg did not return programme loudness measurements.')
    data=json.loads(matches[-1])
    return {'integrated_lufs':float(data['input_i']),
            'true_peak_dbtp':float(data['input_tp']),
            'loudness_range_lu':float(data['input_lra'])}

def gain_for(measured, target_lufs=TARGET_LUFS, maximum_true_peak=MAX_TRUE_PEAK):
    """One constant gain for both channels; never compress or limit transients."""
    loudness=measured['integrated_lufs'];peak=measured['true_peak_dbtp']
    if not math.isfinite(loudness) or not math.isfinite(peak) or loudness < -55:
        raise RuntimeError('Recording is silent or too quiet to normalize safely.')
    # If the peak ceiling prevents -16 LUFS, preserve dynamics rather than
    # switching to loudnorm's dynamic mode or using a limiter.
    return min(target_lufs-loudness,maximum_true_peak-1.0-peak,MAX_BOOST)

def normalization_plan(source, prefilter=None, target_lufs=TARGET_LUFS, maximum_true_peak=MAX_TRUE_PEAK):
    measured=measure_loudness(source,prefilter)
    gain=gain_for(measured,target_lufs,maximum_true_peak)
    filt=','.join(x for x in (prefilter,f'volume={gain:.3f}dB') if x)
    report={'target_lufs':target_lufs,'maximum_true_peak_dbtp':maximum_true_peak,
            'pre_encode_peak_dbtp':maximum_true_peak-1.0,'max_boost_db':MAX_BOOST,
            'before':measured,'applied_gain_db':round(gain,3)}
    return filt,report

def write_report(path,report):
    path.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')

def verify_normalization(path,report,report_path):
    after=measure_loudness(path)
    report['after']={key:(value if math.isfinite(value) else None) for key,value in after.items()}
    write_report(report_path,report)
    if not math.isfinite(after['integrated_lufs']) or not math.isfinite(after['true_peak_dbtp']):
        raise RuntimeError('Encoded audio has invalid or silent loudness measurements.')
    if after['true_peak_dbtp']>report['maximum_true_peak_dbtp']:
        raise RuntimeError('Encoded true peak exceeds the configured ceiling; inspect loudness report before delivery.')
    print(f"Audio: {report['before']['integrated_lufs']:.1f} -> {after['integrated_lufs']:.1f} LUFS; "
          f"{after['true_peak_dbtp']:.1f} dBTP; gain {report['applied_gain_db']:+.1f} dB.",flush=True)
    if abs(after['integrated_lufs']-report['target_lufs'])>.5:
        print('Target limited by peak headroom or maximum boost; original dynamics retained.',flush=True)

def normalize_existing(source):
    """Correct an existing hybrid MP4 without recording or re-encoding its video."""
    source=Path(source).expanduser().resolve()
    if not source.is_file() or source.suffix.lower()!='.mp4':
        raise RuntimeError('Choose an existing finished MP4.')
    if source.stem.endswith('-normalized'):
        raise RuntimeError('Choose the original MP4 rather than a normalized copy.')
    meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',source))
    audio=[s for s in meta['streams'] if s['codec_type']=='audio']
    if len(audio)!=1 or audio[0].get('channels')!=2 or not any(s['codec_type']=='video' for s in meta['streams']):
        raise RuntimeError('Expected a video with one stereo audio stream.')
    final=source.with_name(source.stem+'-normalized.mp4')
    report_path=source.with_name(source.stem+'-normalized-loudness.json')
    if final.exists():
        raise RuntimeError('A normalized output already exists; original left untouched.')
    filt,report=normalization_plan(source)
    with tempfile.TemporaryDirectory(prefix='.ixi-normalize-',dir=source.parent) as tmp:
        candidate=Path(tmp)/'candidate.mp4'
        run('ffmpeg','-hide_banner','-loglevel','warning','-y','-i',source,
            '-map','0','-c','copy','-c:a:0','aac','-b:a:0','256k','-filter:a:0',filt,
            '-movflags','+faststart',candidate)
        verify_normalization(candidate,report,report_path)
        candidate.replace(final)
    print('Normalized video:',final,flush=True)
    print('Original video, baked captions and external SRT files retained.',flush=True)
