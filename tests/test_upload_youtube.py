"""Offline tests: no Google auth, no media uploads."""
import argparse
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import upload_youtube as u


class UploadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.folder = self.root / "outputs" / "clinamen" / "20261227-100000"
        self.folder.mkdir(parents=True)
        self.video = self.folder / "Clinamen-demo-hybrid.mp4"
        self.video.write_bytes(b"fixture video")
        (self.folder / "YouTube.txt").write_text("Clinamen\n\nDemo description\nSuggested visibility: Unlisted\n")
        (self.folder / "thumbnail-preview.jpg").write_bytes(b"fixture thumb")
        for lang in u.LANGUAGES:
            (self.folder / f"Clinamen-demo-{lang}.srt").write_text("1\n00:00:00,000 --> 00:00:05,000\nTest\n")
        self.config = self.root / "config"
        self.config.mkdir()
        self.channel = "UC_TEST"
        self.vid = "abcdefghijk"
        self.args = argparse.Namespace(adopt_video_id=None, retry_pending=False, allow_same_title=False)

    def plan(self):
        return u.build_plan("clinamen", folder=self.folder)

    def test_metadata(self):
        plan = self.plan()
        self.assertEqual(plan["title"], "Clinamen")
        self.assertEqual(plan["description"], "Demo description")
        self.assertEqual(set(plan["tracks"]), set(u.LANGUAGES))
        self.assertEqual(u.body_for(plan)["status"]["privacyStatus"], "private")

    def test_full_height_omits_duplicate_primary_track(self):
        diag=self.folder/'diagnostics';diag.mkdir()
        (diag/'landscape-layout.json').write_text('{"layout":"full-height-separated-v1","primary_language":"en"}')
        self.assertEqual(set(self.plan()['tracks']), {'es','is','eu'})
        self.assertTrue((self.folder/'Clinamen-demo-en.srt').is_file())
        (diag/'landscape-layout.json').write_text('{"layout":"full-height-separated-v1","primary_language":"eu"}')
        self.assertEqual(set(u.build_plan('txalaparta',folder=self.folder)['tracks']), {'en','es','is'})

    def test_narrated_landscape_uploads_all_optional_tracks(self):
        diag=self.folder/'diagnostics';diag.mkdir()
        (diag/'landscape-layout.json').write_text('{"layout":"full-height-narrated-v1","primary_language":"en"}')
        self.assertEqual(set(self.plan()['tracks']),set(u.LANGUAGES))

    def test_select_latest_complete(self):
        (self.folder.parent / "20261227-110000" / "diagnostics").mkdir(parents=True)
        path, video = u.locate("clinamen", output_root=self.folder.parent.parent)
        self.assertEqual(video, self.video)

    def test_portrait_has_no_subs_or_diagnostics(self):
        sub = self.root / "portrait"
        sub.mkdir()
        (sub / "Clinamen-vertical.mp4").write_bytes(b"vertical")
        for file in ("YouTube.txt", "thumbnail-preview.jpg"):
            (sub / file).write_bytes((self.folder / file).read_bytes())
        (sub / "diagnostics").mkdir()
        (sub / "diagnostics" / "Clinamen-vertical-en.srt").write_text("ignored")
        self.assertEqual(u.build_plan("clinamen", True, sub)["tracks"], {})

    def test_missing_caption_rejected(self):
        (self.folder / "Clinamen-demo-eu.srt").unlink()
        with self.assertRaisesRegex(ValueError, "Missing subtitle"):
            self.plan()

    def test_upload_and_resume_metadata(self):
        plan = self.plan()
        api, media = MagicMock(), MagicMock()
        item = {"snippet": {"channelId": self.channel, "title": plan["title"]},
                "status": {"privacyStatus": "private", "uploadStatus": "processed"}}
        with patch.object(u, "matching_titles", return_value=[]), \
             patch.object(u, "upload_video", return_value=self.vid) as upload, \
             patch.object(u, "video_details", return_value=item), \
             patch.object(u, "add_captions", side_effect=[RuntimeError("quota"), None]), \
             patch.object(u, "set_thumbnail") as thumb:
            self.assertEqual(u.run_upload(api, media, plan, self.config, self.channel, self.args), 1)
            self.assertEqual(u.run_upload(api, media, plan, self.config, self.channel, self.args), 0)
            upload.assert_called_once()
            thumb.assert_called_once()
            self.assertEqual(u.read_json(self.folder / u.RECEIPT)["state"], "complete")

    def test_pending_blocks_duplicate(self):
        plan = self.plan()
        api, media = MagicMock(), MagicMock()
        with patch.object(u, "matching_titles", return_value=[]), \
             patch.object(u, "upload_video", side_effect=RuntimeError("interruption")) as upload:
            with self.assertRaisesRegex(RuntimeError, "interruption"):
                u.run_upload(api, media, plan, self.config, self.channel, self.args)
            with self.assertRaisesRegex(ValueError, "Previous upload may have succeeded"):
                u.run_upload(api, media, plan, self.config, self.channel, self.args)
            upload.assert_called_once()

    def test_same_title_blocks_new_video(self):
        with patch.object(u, "matching_titles", return_value=[self.vid]), patch.object(u, "upload_video") as upload:
            with self.assertRaisesRegex(ValueError, "same title"):
                u.run_upload(MagicMock(), MagicMock(), self.plan(), self.config, self.channel, self.args)
            upload.assert_not_called()

    def test_captions_skip_existing_language(self):
        api, media = MagicMock(), MagicMock()
        api.captions().list().execute.return_value = {"items": [{"snippet": {"language": "en"}}]}
        u.add_captions(api, media, self.plan(), self.vid)
        self.assertEqual(api.captions().insert.call_count, 3)

    def test_upload_request_is_private(self):
        api, media = MagicMock(), MagicMock()
        api.videos().insert().next_chunk.return_value = (None, {"id": self.vid})
        self.assertEqual(u.upload_video(api, media, self.plan()), self.vid)
        kwargs = api.videos().insert.call_args.kwargs
        self.assertEqual(kwargs["body"]["status"]["privacyStatus"], "private")
        self.assertFalse(kwargs["notifySubscribers"])


if __name__ == "__main__":
    unittest.main()
