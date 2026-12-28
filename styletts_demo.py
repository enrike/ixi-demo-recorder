"""Generate a short Basque voice audition without recording the app."""
import argparse
from pathlib import Path
import sys
from engine.styletts import StyleTTS

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('speaker',choices=['maider','antton'],nargs='?',default='maider')
    p.add_argument('--text',default='Txalaparta euskal musika-tresna tradizionala da. Bi jotzailek erritmoa elkarlanean sortzen dute.')
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    path=args.output or Path(__file__).resolve().parent/'outputs/voice-tests'/f'styletts-{args.speaker}.wav'
    path=path.expanduser().resolve()
    if path.exists():raise ValueError(f'Refusing to overwrite {path}; use --output for another sample.')
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.stem+'.partial.wav')
    if temp.exists():raise ValueError(f'Remove unfinished sample first: {temp}')
    try:
        StyleTTS(speaker=args.speaker)(args.text,temp)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    print(f'Voice sample: {path}')

if __name__=='__main__':
    try:main()
    except (ValueError,OSError) as exc:sys.exit(str(exc))
