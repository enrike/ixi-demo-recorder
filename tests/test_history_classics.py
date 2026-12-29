"""Regression tests for the history's classic clips, independent of a live browser."""
from pathlib import Path
import subprocess as sp
import tempfile
import unittest

from engine import history_montage as hm
from engine.history_classics import (
    CRYSTAL_COLORS, lauki_layout_counts, verify_crystal_capture,
)


class ClassicHistoryTests(unittest.TestCase):
    def test_only_mixed_lauki_layout_passes_precondition(self):
        grid=[(34+28*i,34+28*j) for i in range(8) for j in range(5)]
        displaced=[(x+3,y+7) for x,y in grid]
        self.assertEqual(lauki_layout_counts(grid),(40,0))
        self.assertEqual(lauki_layout_counts(displaced),(0,40))
        self.assertEqual(lauki_layout_counts(grid+displaced),(40,40))

    def test_old_cache_is_not_used_and_crystals_keep_full_stage(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            cache=root/hm.CLASSIC_CACHE
            cache.mkdir()
            for filename in ('crystals.mp4','crystals-populated-v2.mp4','lauki.mp4','ixi-home.mp4'):
                (cache/filename).touch()
            self.assertIsNone(hm.latest_demo(root,'classic-crystals'))
            self.assertIsNone(hm.latest_demo(root,'classic-lauki'))
            self.assertIsNone(hm.latest_demo(root,'site-ixi-home'))
            self.assertEqual(hm.classic_clip_name('viruses'),'viruses-populated-v2.mp4')
            self.assertIn(('classic-crystals',.6,'full'),hm.PLAN[6])

    def test_actual_encoded_pixels_reject_empty_or_late_blank_stage(self):
        # Synthetic colour swatches only test the visual gate. They are never
        # used as documentary footage. The stage crop excludes the swatches
        # in the mock selector panel, even if those colours match perfectly.
        stage=dict(x=160,y=0,width=480,height=480)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for mode in ('visible','panel-only','late-blank'):
                filters=[]
                for i,color in enumerate(CRYSTAL_COLORS):
                    color='0x'+color[1:]
                    filters.append(f'drawbox=x=20:y={20+40*i}:w=20:h=20:color={color}:t=fill')
                    if mode!='panel-only':
                        enable=":enable='lt(t,4)'" if mode=='late-blank' else ''
                        filters.append(f'drawbox=x={210+100*(i%3)}:y={80+140*(i//3)}:w=20:h=20:color={color}:t=fill'+enable)
                clip=root/(mode+'.mp4')
                sp.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=0xe8f0db:s=640x480:r=10:d=6.5',
                    '-vf',','.join(filters),'-c:v','libx264','-threads','2','-pix_fmt','yuv420p',str(clip)],check=True)
                if mode=='visible':
                    verify_crystal_capture(clip,stage,(640,480))
                else:
                    with self.assertRaisesRegex(RuntimeError,'empty/obscured'):
                        verify_crystal_capture(clip,stage,(640,480))
