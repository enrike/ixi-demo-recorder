"""Read the editorial storyboard once; language labels, not positions, are authoritative."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'storyboards' / 'tutorials'
MARKERS = {
    'EN': set('the and with that we it to can each your by while when from'.split()),
    'ES': set('el la los las que para del por una puedes cuando mientras al con un de y nos cómo dónde'.split()),
    'IS': set('og að við þegar hægt það hans þeirra þeir með hvernig sem ekki á er eru hann hún til því þessi þetta hafa getur'.split()),
    'EU': set('eta bat du dira dute dezake ditu dugu batean bakoitzak bitartean bere da ditugu bakoitza edo dago daude gabe egin mugitu aukerak duenean nahi'.split()),
}

def language_scores(text):
    words = set(re.findall(r'[^\W\d_]+', text.lower(), flags=re.UNICODE))
    return {lang: len(words & markers) for lang, markers in MARKERS.items()}

def load_storyboard(app):
    filename = 'shell' if app=='wiresampler' else app
    text = (ROOT / f'{filename}.md').read_text(encoding='utf-8')
    parts = re.split(r'^## (\d\d:\d\d)–(\d\d:\d\d) \| (.+)\n', text, flags=re.M)
    chapters = []
    for i in range(1, len(parts), 4):
        start, end, title, body = parts[i:i+4]
        if title == 'End':
            continue
        tracks = {}
        for lang, line in re.findall(r'^- \*\*(EN|ES|IS|EU):\*\* (.+)$', body, flags=re.M):
            if lang in tracks:
                raise ValueError(f'{title}: duplicate {lang} track')
            scores = language_scores(line)
            if scores[lang] < 2 or scores[lang] <= max(v for k,v in scores.items() if k != lang):
                raise ValueError(f'{title}: implausible {lang} language')
            sentences = re.split(r'(?<=[.!?])\s+', line)
            if lang == 'EN':
                for sentence in sentences:
                    scores = language_scores(sentence)
                    if any(scores[k] >= 3 and scores[k] > scores['EN'] for k in ('ES','IS','EU')):
                        raise ValueError(f'{title}: non-English sentence: {sentence}')
            tracks[lang] = sentences
        if set(tracks) != set(MARKERS) or len({len(v) for v in tracks.values()}) != 1:
            raise ValueError(f'{title}: missing or misaligned language tracks')
        rows = list(zip(*(tracks[lang] for lang in ('EN','ES','IS','EU'))))
        chapters.append((title, rows))
    if not chapters:
        raise ValueError('Empty tutorial')
    return chapters

def all_rows(chapters):
    return [row for _, rows in chapters for row in rows]
