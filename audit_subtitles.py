#!/usr/bin/env python3
"""Compare local SRTs across completed horizontal application demos; no network."""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess

from engine.captions import read_srt

ROOT = Path(__file__).resolve().parent
LANGS = ('en', 'es', 'eu', 'is')
APPS = ('lauki', 'slicer', 'spindrum', 'stocksynth', 'grainbox', 'clinamen', 'fishtank', 'ixilang', 'txalaparta', 'wiresampler')


def duration(video):
    try:
        result = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                 '-of', 'default=noprint_wrappers=1:nokey=1', str(video)],
                                check=True, capture_output=True, text=True, timeout=15)
        seconds = float(result.stdout)
        mins, remainder = divmod(seconds, 60)
        return f'{int(mins)}:{remainder:04.1f}'
    except (OSError, ValueError, subprocess.SubprocessError):
        return 'duración desconocida'


def canonical(path):
    """Ignore newline/spacing changes, but retain words, punctuation and 1 ms timing."""
    return tuple((round(a * 1000), round(b * 1000), ' '.join(text.split()))
                 for a, b, text in read_srt(path))


def read_run(video):
    prefix = video.name.removesuffix('-hybrid.mp4')
    tracks, errors = {}, {}
    for lang in LANGS:
        path = video.parent / f'{prefix}-{lang}.srt'
        try:
            tracks[lang] = canonical(path)
        except (ValueError, OSError, UnicodeError) as err:
            errors[lang] = 'falta el SRT' if not path.is_file() else f'SRT ilegible: {err}'
    return tracks, errors


def compare(old, new):
    """Compare the same subtitle language from two different finished runs."""
    if old == new:
        return 'identical', 0
    old_text = tuple(c[2] for c in old)
    new_text = tuple(c[2] for c in new)
    if old_text != new_text:
        if ' '.join(old_text) == ' '.join(new_text):
            return 'segmentation', None
        return 'text', None
    delta = max(abs(a - b) for x, y in zip(old, new) for a, b in zip(x[:2], y[:2]))
    return 'timing', delta


def discover(root, requested=None):
    """Only final horizontal delivery videos, not raw captures, history or social edits."""
    root = Path(root)
    candidates = list(requested) if requested else list(APPS)
    if not requested:
        for folder in sorted(root.iterdir()):
            if (folder.is_dir() and folder.name not in candidates
                    and folder.name not in ('ixi-history', 'ixi-tutorial', 'vertical', 'publication')
                    and any(folder.glob('*/*-demo-hybrid.mp4'))):
                candidates.append(folder.name)
    return {app: sorted((p for p in (root / app).glob('*/*-demo-hybrid.mp4')
                         if p.is_file() and p.stat().st_size),
                        key=lambda p: (p.parent.name, p.name), reverse=True)
            for app in candidates}


def audit(root, selected=None, references=None):
    references = references or {}
    groups = discover(root, selected)
    summary = {'identical': [], 'different': [], 'single': [], 'missing': []}
    for app, videos in groups.items():
        print(f'\n{app.upper()} ({len(videos)} renderizados horizontales)')
        if not videos:
            print('  No hay MP4 finales locales.')
            summary['missing'].append(app)
            continue
        reference = videos[0]
        if app in references:
            matches = [p for p in videos if p.parent.name == references[app]]
            if len(matches) != 1:
                raise ValueError(f'{app}: no se encuentra un único renderizado {references[app]}')
            reference = matches[0]
        new, errors = read_run(reference)
        print(f'  REFERENCIA {reference.parent.name} | {duration(reference)} | {len(new)}/4 SRT')
        for lang, error in errors.items():
            print(f'    {lang.upper()}: {error}')
        if len(videos) == 1:
            print('  No hay otras versiones para comparar.')
            summary['single' if not errors else 'missing'].append(app)
            continue
        has_difference = bool(errors)
        for video in videos:
            if video == reference:
                continue
            old, problems = read_run(video)
            results = {lang: compare(old[lang], new[lang]) for lang in LANGS if lang in old and lang in new}
            same = [lang.upper() for lang, (kind, _) in results.items() if kind == 'identical']
            texts = [lang.upper() for lang, (kind, _) in results.items() if kind == 'text']
            segments = [lang.upper() for lang, (kind, _) in results.items() if kind == 'segmentation']
            timings = [(lang.upper(), ms) for lang, (kind, ms) in results.items() if kind == 'timing']
            missing = [lang.upper() for lang in LANGS if lang not in results]
            print(f'  {video.parent.name} | {duration(video)}')
            if len(same) == len(LANGS):
                print('    IDÉNTICOS los cuatro SRT (texto y tiempos).')
                continue
            has_difference = True
            if same:
                print('    Idénticos: ' + ', '.join(same))
            if timings:
                print('    Mismo texto, tiempos distintos: ' + ', '.join(f'{lang} (máx. {ms/1000:.3f}s)' for lang, ms in timings))
            if texts:
                print('    Texto distinto: ' + ', '.join(texts))
            if segments:
                print('    Mismo texto, división en bloques distinta: ' + ', '.join(segments))
            if missing:
                print('    No comparables (SRT ausente o inválido): ' + ', '.join(missing))
                for lang, message in problems.items():
                    print(f'      {lang.upper()}: {message}')
        summary['different' if has_difference else 'identical'].append(app)
    print('\n=== RESUMEN ===')
    print('TODOS LOS RENDERIZADOS TIENEN LOS MISMOS SRT: ' + (', '.join(summary['identical']) or 'ninguno'))
    print('REVISAR (diferencias o archivos no comparables): ' + (', '.join(summary['different']) or 'ninguno'))
    print('Solo un renderizado local comparable: ' + (', '.join(summary['single']) or 'ninguno'))
    print('Sin datos suficientes: ' + (', '.join(summary['missing']) or 'ninguno'))
    print('\nLa duración ayuda a localizar el render publicado, pero no demuestra cuál se subió. No se ha consultado ni modificado YouTube.')
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=ROOT / 'outputs', help='Directorio de renderizados (por defecto outputs).')
    p.add_argument('--app', action='append', help='Limitar a una aplicación (repetible).')
    p.add_argument('--reference', action='append', default=[], metavar='APP=RUN', help='Comparar con un renderizado concreto, no el último.')
    args = p.parse_args()
    if not args.root.is_dir():
        p.error(f'No existe el directorio {args.root}')
    try:
        references = dict(item.split('=', 1) for item in args.reference)
        audit(args.root, args.app, references)
    except (ValueError, OSError) as exc:
        p.error(str(exc))


if __name__ == '__main__':
    main()
