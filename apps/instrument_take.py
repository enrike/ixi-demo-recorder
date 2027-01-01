"""Shared real native capture for the six instrument-specific tutorials."""
import json
import os

from apps.tutorial import TutorialTake
from engine.captions import media_duration
from engine.instrument_storyboard import load_storyboard, all_rows
from engine.narration import PreparedSpeech, standard_synth, speech_text
from engine.recorder import Recorder
from engine.tutorial_audio import volume
from engine.util import output

OUTRO = 6

def validate_audio(path,cues,diagnostic,chapters):
    meta=json.loads(output('ffprobe','-v','error','-show_streams','-of','json',path))
    if not any(s['codec_type']=='video' for s in meta['streams']) or not any(
            s['codec_type']=='audio' and s['channels']==2 for s in meta['streams']):
        raise RuntimeError('Instrument tutorial requires real stereo capture.')
    overall=volume(path)
    report=[]
    index=0
    for title,rows in chapters:
        start,end=cues[index][0],cues[index+len(rows)-1][1]
        report.append({'chapter':title,'start':start,'end':end,**volume(path,start,end)})
        index+=len(rows)
    duration=media_duration(path)
    tail=volume(path,max(0,duration-OUTRO),duration)
    report.append({'chapter':'end card source',**tail})
    (diagnostic/'tutorial-audio.json').write_text(json.dumps({'overall':overall,'chapters':report},indent=2)+'\n')
    for item in [overall,*report]:
        if item['mean_dbfs'] is None or item['mean_dbfs'] < -57:
            raise RuntimeError('Missing real app sound: '+item.get('chapter','overall'))
        if item['peak_dbfs'] is None or item['peak_dbfs'] > -.1:
            raise RuntimeError('Possible clipping: '+item.get('chapter','overall'))

class InstrumentTake(TutorialTake):
    """Measure and retain English speech; bind exactly one action to each sentence."""
    app_id = None
    ACTIONS = ()

    @property
    def chapters(self):
        return load_storyboard(self.app_id)
    @property
    def rows(self):
        return all_rows(self.chapters)

    def scene_actions(self):
        chapters=self.chapters
        if len(self.ACTIONS)!=len(chapters):
            raise ValueError('Storyboard/action count mismatch: '+self.app_id)
        actions=[]
        for (title,rows),names in zip(chapters,self.ACTIONS):
            if len(rows)!=len(names):raise ValueError('Sentence/action mismatch: '+title)
            for row,name in zip(rows,names):
                action=getattr(self,name,None)
                if not callable(action):raise ValueError('Missing action: '+name)
                actions.append((row[0],name,action))
        if actions[0][1]!='intro':raise ValueError('First action must be the capture introduction.')
        return actions

    def prepare_narration(self):
        self.scene_actions()
        rows=self.rows
        synth,credit=standard_synth('en')
        speech=PreparedSpeech(synth,self.diagnostic/'prepared-voice','en')
        speech.prepare_many(en for en,*_ in rows)
        self.tutorial_lengths={en:speech.prepare(en) for en,*_ in rows}
        (self.diagnostic/'prepared-voice.json').write_text(json.dumps({
            'language':'en','credit':credit,'rows':[{'text':en,'clip':speech.clips[speech_text(en,'en')].name} for en,*_ in rows]
        },indent=2,ensure_ascii=False)+'\n')
        self.env['XCURSOR_SIZE']='48'
        os.environ['XCURSOR_SIZE']='48'

    def start_capture(self):
        self.intro_caption=self.rows[0][0]
        self.intro_seconds=max(5,self.tutorial_lengths[self.intro_caption]+.8)
        g=self.geo
        self.marks={'size':[g.w//2*2,g.h//2*2],'pointer':[],'clicks':[],'focus':[]}
        Recorder.start_capture(self)

    def perform(self):
        for en,name,action in self.scene_actions()[1:]:
            self.begin(name,en)
            self.hold(.35)
            action()
            self.hold(max(.65,self.tutorial_lengths[en]+.8-(self.elapsed()-self.cues[-1][0])))
            self.end_scene()
        self.cues[-1][1]=self.elapsed()
        # Real sound continues under the end card. Margin for recorder start
        # and frame rounding; never shorten the last spoken sentence.
        self.hold(OUTRO+1.6)

    def finish(self):
        self.close_capture()
        duration=media_duration(self.raw)
        if [c[2] for c in self.cues]!=[row[0] for row in self.rows] or duration-self.cues[-1][1]<OUTRO:
            raise RuntimeError('Incomplete tutorial or missing outro sound.')
        (self.diagnostic/'tutorial-marks.json').write_text(json.dumps(self.marks))
        validate_audio(self.raw,self.cues,self.diagnostic,self.chapters)
        self.raw.replace(self.diagnostic/'tutorial-source.mkv')
        (self.diagnostic/'tutorial-cues.json').write_text(json.dumps({
            'app':self.app_id+'-tutorial','source':'native-instrument-tutorial','duration':duration,
            'scenes':self.cues},indent=2,ensure_ascii=False)+'\n')
        print('Complete tutorial capture:',self.diagnostic/'tutorial-source.mkv',flush=True)

    def intro(self):pass
    def highlight(self,p):
        self.move(p);self.focus_rect(p[0]-24,p[1]-24,48,48,2);self.hold(.6)
    def show(self,name):
        self.highlight(self.controls[name])
    def settle(self,seconds=1.2):
        """Short listening hold following an actual audible change."""
        self.hold(seconds)
    def double_click(self,p):
        self.move(p);self.point_event('clicks',p);self.x('click','--repeat',2,1);self.hold(.35)
