"""Generate matched Txalaparta cue audio for offline use (no app recording)."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import wave
import zipfile

from apps import txalaparta as app
from engine.captions import localized_cues
from engine.narration import speech_text
from engine.styletts import StyleTTS
from record_demo import scene_messages

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--speaker',choices=('maider','antton'),default='maider')
    args=parser.parse_args()
    output=args.output.resolve()
    if output.exists():raise ValueError('Refusing to overwrite '+str(output))
    messages=scene_messages(app,app.TxalapartaRecorder)
    texts=[speech_text(t,'eu') for _,_,t in localized_cues([[0,1,t] for t in messages],app.TRANSLATIONS,'eu')]
    synth=StyleTTS(speaker=args.speaker)
    with tempfile.TemporaryDirectory(prefix='ixi-voice-export-') as tmp:
        jobs=[(text,Path(tmp)/(hashlib.sha256(text.encode('utf-8')).hexdigest()+'.wav')) for text in dict.fromkeys(texts)]
        synth.batch(jobs)
        manifest={'engine':'HiTZ/StyleTTS2-eu','speaker':args.speaker,'app':'txalaparta','language':'eu','cues':[]}
        output.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(output,'x',zipfile.ZIP_DEFLATED) as z:
            for text,path in jobs:
                with wave.open(str(path),'rb') as wav:
                    seconds=wav.getnframes()/wav.getframerate()
                manifest['cues'].append({'text':text,'file':path.name,'seconds':seconds})
                z.write(path,path.name)
            z.writestr('manifest.json',json.dumps(manifest,ensure_ascii=False,indent=2))
    print(f'{len(jobs)} cues exported: {output}')

if __name__=='__main__':main()
