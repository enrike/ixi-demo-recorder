#!/usr/bin/env python3
"""Make a local voice preview of a completed horizontal demo."""
import argparse
from pathlib import Path
import subprocess
from engine.narration import DEFAULT_MODEL, narrate, piper_synth, standard_synth

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app',help='Recorder profile, e.g. clinamen')
    parser.add_argument('--video',type=Path,help='Exact completed landscape hybrid MP4 (instead of latest)')
    parser.add_argument('--model',type=Path,help='Piper .onnx voice (default: en_GB-alba-medium)')
    parser.add_argument('--language',choices=('en','es','is','eu'),help='Subtitle language; default English, Euskara for Txalaparta')
    parser.add_argument('--duck-db',type=float,default=6,help='Instrument attenuation during speech, default 6 dB')
    parser.add_argument('--max-speed',type=float,default=1.35,help='Maximum speech speed factor for tight cues')
    parser.add_argument('--output',type=Path,help='Alternative preview filename (must not exist)')
    args=parser.parse_args()
    try:
        if not args.app or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.app):
            raise ValueError('Choose a recorder profile.')
        language=args.language or ('eu' if args.app=='txalaparta' else 'en')
        if language not in ('en','eu') and args.model is None:
            raise ValueError('For a non-English/non-Basque preview, supply a compatible Piper voice with --model.')
        if args.video:
            source=args.video.expanduser().resolve()
        else:
            paths=list((ROOT/'outputs'/args.app).glob('*/*-demo-hybrid.mp4'))
            if not paths:raise ValueError('No completed horizontal video for '+args.app)
            source=max(paths,key=lambda p:p.stat().st_mtime)
        suffix=next((x for x in ('-hybrid','-overlay-separated','-overlay-preview') if source.stem.endswith('-demo'+x)),None)
        if source.suffix.lower()!='.mp4' or suffix is None:
            raise ValueError('Choose a completed hybrid or permanent-caption overlay preview MP4.')
        prefix=source.stem.removesuffix(suffix)
        captions=source.with_name(prefix+'-'+language+'.srt')
        final=args.output or source.with_name(prefix+'-voice-preview.mp4')
        print('Video:',source,flush=True)
        print('Captions:',captions,flush=True)
        synth=piper_synth(args.model) if args.model else standard_synth(language)[0]
        # Do not add a second narration to a new production master.
        marker=source.parent/'diagnostics'/'landscape-layout.json'
        if marker.is_file() and 'full-height-narrated-v1' in marker.read_text():
            raise ValueError('This video already has narration; choose an old un-narrated recording.')
        narrate(source,captions,final,synth,
                duck_db=args.duck_db,max_speed=args.max_speed,language=language)
    except (ValueError,OSError,RuntimeError,subprocess.CalledProcessError) as err:
        parser.error(str(err))

if __name__=='__main__':main()
