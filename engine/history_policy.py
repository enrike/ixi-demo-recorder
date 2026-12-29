"""Media provenance for music-free history masters and mobile Txalaparta."""
import json
from pathlib import Path

POLICY_FILE='history-capture-policy.json'


def write_history_policy(diagnostic,soundtrack=None):
    """Mark a capture made without navigating to the desktop Txalaparta app."""
    data={'version':1,'txalaparta':'mobile-only',
          'background_music':bool(soundtrack),
          'website_audio':'muted' if soundtrack is None else 'explicit-local-soundtrack'}
    (Path(diagnostic)/POLICY_FILE).write_text(json.dumps(data,indent=2)+'\n')


def read_history_policy(diagnostic):
    try:
        data=json.loads((Path(diagnostic)/POLICY_FILE).read_text())
        if data.get('version')==1 and data.get('txalaparta')=='mobile-only':return data
    except (OSError,ValueError,TypeError,AttributeError):pass
    return None


def require_music_free_master(diagnostic):
    data=read_history_policy(diagnostic)
    if not data or data.get('background_music') is not False or data.get('website_audio')!='muted':
        raise ValueError('This older documentary master contains the background soundtrack or desktop Txalaparta. '
                         'Record one new music-free master: ./record-demo.sh ixi-history. '
                         'Then --montage can reuse that master.')


def is_mobile_txalaparta(diagnostic):
    """Only choose actual portrait touch-browser captures, not desktop demos."""
    try:
        viewport=json.loads((Path(diagnostic)/'browser-viewport.json').read_text())
        w,h=float(viewport['width']),float(viewport['height'])
        return 0<w<=600 and h>w and float(viewport['touch'])>0
    except (ValueError,TypeError,KeyError,OSError):return False
