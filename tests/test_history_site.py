"""Navigation regression tests for the two real ixi website layouts."""
import unittest
from unittest.mock import Mock, call, patch

from engine.history_site import (MAIN, FRAME, site_content, navigate_body,
                                 scroll_content, highlight_content, goto, show_remembered_view)

ROOT='https://www.ixi-audio.net/'
WRAPPER='content/software.html'
BODY='content/body_software_ixilang.html'


def fixture(modern):
    page=Mock()
    main=Mock()
    combined=Mock()
    frame=Mock()
    main.count.return_value=int(modern)
    for scope in (page,main,frame):
        scope.get_by_text.return_value.first.count.return_value=1
    page.locator.side_effect={MAIN:main,f'{MAIN}, {FRAME}':combined}.__getitem__
    page.frame.return_value=frame
    page.goto.return_value.ok=True
    frame.goto.return_value.ok=True
    return page,main,combined,frame


class HistorySiteTests(unittest.TestCase):
    def test_modern_home_does_not_wait_for_old_frame(self):
        page,main,combined,_=fixture(True)
        self.assertEqual(site_content(page),('frameless',main))
        combined.first.wait_for.assert_called_once_with(state='attached',timeout=20000)
        main.wait_for.assert_called_once_with(state='visible',timeout=20000)
        page.frame.assert_not_called()

    def test_legacy_home_uses_existing_body_frame(self):
        page,_,combined,frame=fixture(False)
        self.assertEqual(site_content(page),('frameset',frame))
        combined.first.wait_for.assert_called_once()
        page.frame.assert_called_once_with(name='body')
        frame.locator.assert_called_once_with('body')

    def test_modern_body_page_is_opened_directly(self):
        page,_,_,frame=fixture(True)
        self.assertEqual(navigate_body(page,ROOT,WRAPPER,BODY,'frameless'),'frameless')
        page.goto.assert_called_once_with(ROOT+BODY,wait_until='domcontentloaded',timeout=45000)
        frame.goto.assert_not_called()

    def test_legacy_body_page_is_opened_inside_wrapper(self):
        page,_,_,frame=fixture(False)
        self.assertEqual(navigate_body(page,ROOT,WRAPPER,BODY,'frameset'),'frameset')
        page.goto.assert_called_once_with(ROOT+WRAPPER,wait_until='domcontentloaded',timeout=45000)
        frame.goto.assert_called_once_with(ROOT+BODY,wait_until='domcontentloaded',timeout=45000)

    def test_legacy_wrapper_redirected_to_modern_site(self):
        page,_,_,frame=fixture(True)
        self.assertEqual(navigate_body(page,ROOT,WRAPPER,BODY,'frameset'),'frameless')
        self.assertEqual(page.goto.call_args_list,[
            call(ROOT+WRAPPER,wait_until='domcontentloaded',timeout=45000),
            call(ROOT+BODY,wait_until='domcontentloaded',timeout=45000)])
        frame.goto.assert_not_called()

    def test_scroll_and_highlight_modern_content_not_outer_page(self):
        page,main,_,_=fixture(True)
        scroll_content(page,300)
        js,n=main.evaluate.call_args.args
        self.assertEqual(n,300)
        self.assertIn('el.scrollBy',js)
        self.assertIn('window.scrollBy',js) # mobile fallback
        page.evaluate.assert_not_called()
        highlight_content(page,'ixi lang')
        main.get_by_text.assert_called_once_with('ixi lang',exact=False)

    def test_scroll_and_highlight_legacy_and_external_pages(self):
        page,_,_,frame=fixture(False)
        scroll_content(page,300)
        frame.evaluate.assert_called_once()
        highlight_content(page,'ixi lang')
        frame.get_by_text.assert_called_once_with('ixi lang',exact=False)
        page.reset_mock()
        scroll_content(page,200,False)
        highlight_content(page,'External',False)
        page.evaluate.assert_called_once()
        page.get_by_text.assert_called_once_with('External',exact=False)
        page.locator.assert_not_called()

    def test_transient_disconnect_retries_and_recovers(self):
        page,_,_,_=fixture(True)
        page.goto.side_effect=[RuntimeError('net::ERR_INTERNET_DISCONNECTED'),RuntimeError('net::ERR_NETWORK_CHANGED'),page.goto.return_value]
        with patch('engine.history_site.sleep') as wait:
            goto(page,ROOT+BODY)
        self.assertEqual(page.goto.call_count,3)
        self.assertEqual(wait.call_args_list,[call(2),call(4)])

    def test_permanent_disconnect_is_bounded(self):
        page,_,_,_=fixture(True)
        page.goto.side_effect=RuntimeError('net::ERR_INTERNET_DISCONNECTED')
        with patch('engine.history_site.sleep'),self.assertRaisesRegex(RuntimeError,'ERR_INTERNET_DISCONNECTED'):
            goto(page,ROOT+BODY)
        self.assertEqual(page.goto.call_count,3)

    def test_cached_closing_view_needs_no_live_navigation(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            image=Path(t)/'view.png';image.write_bytes(b'actual image bytes')
            page=Mock()
            show_remembered_view(page,image)
            self.assertIn('data:image/png;base64,',page.set_content.call_args.args[0])
            page.evaluate.assert_called_once()
            page.goto.assert_not_called()

    def test_http_failure_is_explicit(self):
        page,_,_,_=fixture(True)
        page.goto.return_value.ok=False
        page.goto.return_value.status=404
        with self.assertRaisesRegex(RuntimeError,'HTTP 404'):
            goto(page,ROOT+BODY)
        page.goto.assert_called_once()


if __name__=='__main__':
    unittest.main()
