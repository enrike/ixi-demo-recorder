from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

import audit_subtitles as audit


class SubtitleAuditTests(unittest.TestCase):
    def run_folder(self, root, app, run, start='00:00:00,000', text='A cue', missing=()):
        folder = root / app / run
        folder.mkdir(parents=True)
        (folder / f'{app}-demo-hybrid.mp4').write_bytes(b'finished')
        for lang in audit.LANGS:
            if lang not in missing:
                (folder / f'{app}-demo-{lang}.srt').write_text(
                    f'1\n{start} --> 00:00:04,000\n{text}\n', encoding='utf-8')
        return folder

    def test_compare_all_completed_runs_and_never_social_or_history(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.run_folder(root, 'lauki', '20260101')
            self.run_folder(root, 'lauki', '20260102', text='A\ncue')
            self.run_folder(root, 'slicer', '20260101')
            self.run_folder(root, 'slicer', '20260102', start='00:00:01,000')
            self.run_folder(root, 'clinamen', '20260101', missing=('en',))
            self.run_folder(root, 'clinamen', '20260102', text='Changed')
            self.run_folder(root, 'ixilang', '20260101')
            self.run_folder(root, 'ixi-history', '20260101')
            self.run_folder(root / 'vertical', 'lauki', '20260101')
            with patch.object(audit, 'duration', return_value='0:04.0'), redirect_stdout(StringIO()) as out:
                result = audit.audit(root)
            self.assertEqual(result['identical'], ['lauki'])
            self.assertIn('slicer', result['different'])
            self.assertIn('clinamen', result['different'])
            self.assertIn('ixilang', result['single'])
            self.assertNotIn('IXI-HISTORY', out.getvalue())
            self.assertIn('1.000s', out.getvalue())
            self.assertIn('No comparables', out.getvalue())

    def test_text_segmentation_and_explicit_reference(self):
        self.assertEqual(audit.compare(((0, 1000, 'a b'),), ((0, 500, 'a'), (500, 1000, 'b'))), ('segmentation', None))
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.run_folder(root, 'lauki', '20260101')
            self.run_folder(root, 'lauki', '20260102')
            with patch.object(audit, 'duration', return_value='0:04.0'), redirect_stdout(StringIO()) as out:
                audit.audit(root, ['lauki'], {'lauki': '20260101'})
            self.assertIn('REFERENCIA 20260101', out.getvalue())


if __name__ == '__main__':
    unittest.main()
