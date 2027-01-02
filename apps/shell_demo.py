"""Performance-first Shell take: reuse native gestures, not tutorial footage."""
import json
from apps.tutorial_shell import ShellTutorial
from apps.instrument_take import validate_audio
from engine.captions import media_duration
from engine.tutorial_audio import volume

OUTRO = 6
LISTEN = 12

class ShellDemo(ShellTutorial):
    public_name = 'WIRESAMPLER'
    STEPS = ('intro','finish_sampling','spatial','voices','direction',
             'record_path','reshape','resample')

    @property
    def chapters(self):
        from engine.shell_demo import read_script
        return [(s['title'],[s['text']]) for s in read_script(self.public_name) if s['text']]

    def scene_actions(self):
        if len(self.rows)!=len(self.STEPS):
            raise ValueError('WIRESAMPLER demo storyboard/action count mismatch.')
        return [(row[0],name,getattr(self,name)) for row,name in zip(self.rows,self.STEPS)]

    def prepare_app(self):
        super().prepare_app()
        # Set the input and beat unit before filming, not while explaining.
        self.input_source()

    def capture_intro(self):
        # The input starts only after JACK capture is connected. The first
        # slot completes under the opening voice, not in an off-camera edit.
        self.gate.touch()
        self.hold(.3)
        self.ctrl('sampling')
        self.input_started=self.elapsed()
        self.hold(max(.2,self.intro_seconds-self.elapsed()))

    def finish_sampling(self):
        elapsed=self.elapsed()-self.input_started
        self.hold(max(0,self.input_seconds+60/self.bpm_value+.15-elapsed))
        if self.input_player.poll() is not None:
            raise RuntimeError('Guitar input stopped unexpectedly.')
        self.stop_input()

    def spatial(self):
        self.pan()
        self.move_shape(3,(.37,.19))

    def voices(self):
        self.select_points()
        self.add_point()
        self.move_point()
        self.second_point()
        self.point_volume()

    def direction(self):
        self.select(3)
        self.ctrl('loop_way')  # supplied session starts in Forward

    def reshape(self):
        self.enable_path_edit()
        self.edit_path()

    def resample(self):
        self.protect()
        self.output_source()
        self.sample()
        self.stop_sample()
        self.new_loop()

    def performance(self):
        self.move_shape(4,(.85,.45))
        self.key('Escape')

    def perform(self):
        from engine.shell_demo import read_script
        steps=read_script(self.public_name)
        for step,(en,name,action) in zip(steps[1:],self.scene_actions()[1:]):
            self.begin(name,en)
            self.hold(.35)
            action()
            # Musical listening time follows the chosen gesture; speech is
            # never accelerated, and the editorial runtime is only a target.
            target=max(step['seconds'],self.tutorial_lengths[en]+.8)
            self.hold(max(.65,target-(self.elapsed()-self.cues[-1][0])))
            self.end_scene()
        self.cues[-1][1]=self.elapsed()
        self.performance_start=self.elapsed()
        self.performance()
        self.hold(max(0,LISTEN-(self.elapsed()-self.performance_start)))
        self.snapshot('final-performance')
        self.hold(OUTRO+1.6)

    def finish(self):
        self.close_capture()
        duration=media_duration(self.raw)
        if ([c[2] for c in self.cues]!=[row[0] for row in self.rows]
                or duration-self.cues[-1][1]<LISTEN+OUTRO):
            raise RuntimeError('Incomplete WIRESAMPLER demo or missing musical ending.')
        # Opening sampling and the buildup form one audible chapter; the
        # first instant may legitimately be silent before the first slot.
        chapters=self.chapters
        combined=[('Live input and loop buildup',chapters[0][1]+chapters[1][1]),*chapters[2:]]
        validate_audio(self.raw,self.cues,self.diagnostic,combined)
        end=volume(self.raw,self.cues[-1][1],duration-OUTRO)
        if end['mean_dbfs'] is None or end['mean_dbfs'] < -57:
            raise RuntimeError('Missing real app sound in the final performance.')
        if end['peak_dbfs'] is None or end['peak_dbfs'] > -.1:
            raise RuntimeError('Possible clipping in final performance.')
        self.raw.replace(self.diagnostic/'demo-source.mkv')
        (self.diagnostic/'demo-cues.json').write_text(json.dumps({
            'app':'wiresampler','source':'native-wiresampler-demo','name':self.public_name,
            'duration':duration,'scenes':self.cues,'performance_audio':end,
        },indent=2,ensure_ascii=False)+'\n')
        print('Complete WIRESAMPLER demo capture:',self.diagnostic/'demo-source.mkv',flush=True)
