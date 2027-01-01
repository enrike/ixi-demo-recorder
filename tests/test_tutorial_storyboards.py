"""Structural and conservative language-slot checks for the instrument scripts.

This is not a translation-quality model. Common function words catch gross
language mixups such as a Spanish paragraph accidentally assigned to EN.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'storyboards' / 'tutorials'
APPS = {'lauki', 'slicer', 'spindrum', 'stocksynth', 'grainbox', 'clinamen', 'shell'}
MARKERS = {
    'EN': set('the and with that we it to can each your by while when from'.split()),
    'ES': set('el la los las que para del por una puedes cuando mientras al con un de y nos cómo dónde'.split()),
    'IS': set('og að við þegar hægt það hans þeirra þeir með hvernig sem ekki á er eru hann hún til því þessi þetta hafa getur'.split()),
    'EU': set('eta bat du dira dute dezake ditu dugu batean bakoitzak bitartean bere da ditugu bakoitza edo dago daude gabe egin mugitu aukerak duenean nahi'.split()),
}


def language_scores(text):
    words = set(re.findall(r'[^\W\d_]+', text.lower(), flags=re.UNICODE))
    return {lang: len(words & markers) for lang, markers in MARKERS.items()}


def plausible_language(text, lang):
    scores = language_scores(text)
    return scores[lang] >= 2 and scores[lang] > max(v for k, v in scores.items() if k != lang)


def seconds(stamp):
    m, s = map(int, stamp.split(':'))
    if s >= 60:
        raise ValueError(stamp)
    return 60 * m + s


class TutorialStoryboards(unittest.TestCase):
    def test_scripts_have_contiguous_chapters_and_distinct_languages(self):
        self.assertEqual({p.stem for p in ROOT.glob('*.md') if p.name != 'README.md'}, APPS)
        for app in sorted(APPS):
            text = (ROOT / f'{app}.md').read_text(encoding='utf-8')
            chapters = re.split(r'^## (\d\d:\d\d)–(\d\d:\d\d) \| (.+)\n', text, flags=re.M)
            self.assertGreaterEqual((len(chapters)-1)//4, 8)
            self.assertIn('[Common controls](../ixi-tutorial.md)', chapters[0])
            previous = 0
            for i in range(1, len(chapters), 4):
                start, end, heading, body = chapters[i:i+4]
                start, end = seconds(start), seconds(end)
                self.assertEqual(start, previous, (app, heading))
                self.assertGreater(end, start, (app, heading))
                previous = end
                self.assertIn('**Action:**', body, (app, heading))
                cues = re.findall(r'^- \*\*(EN|ES|IS|EU):\*\* (.+)$', body, flags=re.M)
                if heading == 'End':
                    self.assertEqual(end-start, 6)
                    self.assertEqual(cues, [])
                    self.assertIn('No narration.', body)
                else:
                    self.assertEqual([lang for lang, _ in cues], ['EN', 'ES', 'IS', 'EU'], (app, heading))
                    self.assertEqual(len(set(v for _, v in cues)), 4, (app, heading))
                    for lang, cue in cues:
                        self.assertTrue(plausible_language(cue, lang),
                                        (app, heading, lang, language_scores(cue), cue))
                    en = dict(cues)['EN']
                    for sentence in re.split(r'(?<=[.!?])\s+', en):
                        scores = language_scores(sentence)
                        self.assertFalse(any(scores[k]>=3 and scores[k]>scores['EN']
                                             for k in ('ES','IS','EU')), (app, heading, sentence))
                    # An editorial guard, not a TTS timing guarantee.
                    self.assertLessEqual(len(en.split()), (end-start)*3, (app, heading))
            self.assertEqual(heading, 'End')
            self.assertTrue(180 <= previous <= 300, app)

    def test_spanish_paragraph_cannot_be_english(self):
        wrong = 'Cuando los elementos de ixi tienen Mute y Lock, puedes silenciarlos o protegerlos sin eliminarlos. Al seleccionar varios elementos, el control de volumen conserva sus niveles relativos.'
        self.assertFalse(plausible_language(wrong, 'EN'))
        self.assertTrue(plausible_language(wrong, 'ES'))


if __name__ == '__main__':
    unittest.main()
