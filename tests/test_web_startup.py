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
