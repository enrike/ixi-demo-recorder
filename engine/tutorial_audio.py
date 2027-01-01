"""Audio validation specific to the additional tutorial take.

The final chapters describe settings and audio devices, not a musical outro.
Keep strict checks on the actual demonstrations and never replace their sound.
"""
import json
import re
import subprocess as sp

from apps.tutorial_text import ORDER
from engine.util import output

# These scenes execute audible gestures. Session reset and settings can
# legitimately be silent (and the device dialog can interrupt the audio).
AUDIBLE_COMMON = ('shortcuts', 'drag_files', 'copy_items', 'mute_lock')


def volume(path, start=None, end=None):
    cmd=['ffmpeg','-hide_banner']
    if start is not None:cmd+=['-ss',str(start)]
    cmd+=['-i',str(path)]
    if end is not None:cmd+=['-t',str(end-start)]
    cmd+=['-map','0:a:0','-vn','-af','volumedetect','-f','null','-']
    info=sp.run(cmd,capture_output=True,text=True,check=True).stderr
    def read(key):
        match=re.search(rf'{key}:\s*(-?[\d.]+) dB',info)
        return float(match[1]) if match else None
    return {'mean_dbfs':read('mean_volume'),'peak_dbfs':read('max_volume')}


def validate_common_audio(path,cues,diagnostic):
    meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
    audio=[s for s in meta['streams'] if s['codec_type']=='audio']
    if len(audio)!=1 or audio[0].get('channels')!=2 or not any(s['codec_type']=='video' for s in meta['streams']):
        raise RuntimeError('Common tutorial requires captured video and stereo app sound.')
    if len(cues)!=len(ORDER['lauki-common']):
        raise RuntimeError('Incomplete common tutorial audio timeline.')
    overall=volume(path)
    report={'overall':overall,'scenes':[]}
    for key,(a,b,_) in zip(ORDER['lauki-common'],cues):
        report['scenes'].append({'scene':key,'start':a,'end':b,**volume(path,a,b)})
    (diagnostic/'common-audio-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if overall['mean_dbfs'] is None or overall['mean_dbfs'] < -57:
        raise RuntimeError('Common tutorial is silent; refusing recovery.')
    if overall['peak_dbfs'] is None or overall['peak_dbfs'] > -.1:
        raise RuntimeError('Common tutorial has possible clipping; refusing recovery.')
    for scene in report['scenes']:
        if scene['scene'] in AUDIBLE_COMMON and (scene['mean_dbfs'] is None or scene['mean_dbfs'] < -57):
            raise RuntimeError('Missing app sound in common tutorial scene: '+scene['scene'])
    # Report, rather than hide, intentional or unexpected silence in the
    # non-musical settings chapters.
    quiet=[s['scene'] for s in report['scenes'] if s['mean_dbfs'] is None or s['mean_dbfs'] < -57]
    if quiet:print('Common tutorial quiet chapters:',', '.join(quiet),flush=True)
    return report
