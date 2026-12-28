"""Offline pre-capture tests for Chromium fullscreen prompts."""
import unittest
from unittest.mock import patch, Mock
from engine.web import WebRecorder

class BrowserStartupTests(unittest.TestCase):
    def recorder(self):
        r=object.__new__(WebRecorder)
        r.size=(1024,600)
        r.window_fills_screen=Mock(return_value=True)
        return r

    def test_windowed_screen_is_larger_than_capture(self):
        from engine.history_classics import ClassicsRecorder
        from apps.ixi_history import IxiHistoryRecorder
        for cls in (ClassicsRecorder,IxiHistoryRecorder):
            self.assertTrue(cls.windowed_capture)
            w,h=cls.size;sw,sh=cls.screen_size()
            self.assertGreaterEqual(sw,w+260)
            self.assertGreaterEqual(sh,h+156)

    def test_calibration_origin_is_not_desktop_origin(self):
        w,h=16,8;sw,sh=40,28;x,y=5,12
        colour=(41,237,177)
        raw=bytearray(sw*sh*3)
        for row in range(y,y+h):
            offset=(row*sw+x)*3
            raw[offset:offset+3*w]=bytes(colour)*w
        self.assertEqual(WebRecorder.locate_colour_rect(bytes(raw),(sw,sh),(w,h),colour),(x,y))

    def test_windowed_geometry_guard(self):
        r=self.recorder()
        r.windowed_capture=True
        r.capture_window=('1',3,5,1290,760)
        r.windowed_geometry=Mock(return_value=r.capture_window)
        r.page=Mock()
        r.page.evaluate.return_value=[1024,600,False]
        r.check_windowed_capture()
        r.page.evaluate.return_value=[1024,600,True]
        with self.assertRaisesRegex(RuntimeError,'entered web fullscreen'):
            r.check_windowed_capture()
        r.windowed_geometry.return_value=('1',4,5,1290,760)
        with self.assertRaisesRegex(RuntimeError,'moved or resized'):
            r.check_windowed_capture()

    @patch('engine.web.sleep')
    @patch('engine.web.run')
    @patch('engine.web.output',return_value='X=20\nY=5\nSCREEN=0\n')
    def test_wait_for_fullscreen_bubble_before_capture(self,output,run,sleep):
        r=self.recorder()
        r.settle_fullscreen()
        run.assert_called_once_with('xdotool','mousemove',1022,598)
        sleep.assert_called_once_with(10)
        self.assertEqual(r.window_fills_screen.call_count,2)

    @patch('engine.web.sleep')
    @patch('engine.web.run')
    @patch('engine.web.output',return_value='X=20\nY=300\nSCREEN=0\n')
    def test_leave_pointer_alone_and_recheck_geometry(self,output,run,sleep):
        r=self.recorder();r.window_fills_screen.side_effect=[True,False]
        with self.assertRaisesRegex(RuntimeError,'lost fullscreen while waiting'):
            r.settle_fullscreen()
        run.assert_not_called()
        sleep.assert_called_once_with(10)

