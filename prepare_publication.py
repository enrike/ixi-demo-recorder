#!/usr/bin/env python3
"""Stage one self-contained local upload package per horizontal demo, without uploading."""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from audit_subtitles import APPS
from engine.captions import LANGUAGES, read_srt
from upload_youtube import digest, pick_video, validate_media

ROOT = Path(__file__).resolve().parent
PUBLICATION = 'publication'
MANIFEST = 'render.json'


def latest_run(root, app):
    """Select the newest final MP4, never an older run just because its SRTs exist."""
    base = Path(root) / app
    runs = sorted({p.parent for p in base.glob('*/*-demo-hybrid.mp4') if p.is_file()},
                  key=lambda p: p.name, reverse=True)
    if not runs:
        raise ValueError(f'No finished horizontal video in {base}')
    return runs[0]


def check_package(run):
    video = pick_video(run, False)
    duration = validate_media({'video': video, 'vertical': False})
    if not math.isfinite(duration):
        raise ValueError(f'Invalid duration: {video}')
    prefix = video.name.removesuffix('-hybrid.mp4')
    paths = [video, run / 'thumbnail-preview.jpg', run / 'YouTube.txt']
    tracks = [run / f'{prefix}-{lang}.srt' for lang in LANGUAGES]
    paths.extend(tracks)
    for path in paths:
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f'Missing or empty delivery file: {path}')
    timings = None
    for path in tracks:
        cues = read_srt(path)
        intervals = [(a, b) for a, b, text in cues]
        if (any(not math.isfinite(a) or not math.isfinite(b) or a < 0
                or b > duration + .1 or not text.strip() for a, b, text in cues)
                or intervals != sorted(intervals)):
            raise ValueError(f'Subtitles outside the video or not ordered: {path}')
        if timings is not None and intervals != timings:
            raise ValueError(f'Subtitle timing differs between languages: {path}')
        timings = intervals
    return paths, duration


def verify_managed(folder, app):
    """Never remove a directory we didn't generate, or extra files added by the user."""
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f'Refusing to overwrite an unmanaged path: {folder}')
    marker = folder / MANIFEST
    if not marker.is_file():
        raise ValueError(f'Refusing to overwrite a folder without {MANIFEST}: {folder}')
    data = json.loads(marker.read_text(encoding='utf-8'))
    if (not isinstance(data, dict) or data.get('app') != app or data.get('schema') != 1
            or not isinstance(data.get('sha256'), dict)
            or not set(p.name for p in folder.iterdir()) <= set(data['sha256']) | {MANIFEST}):
        raise ValueError(f'Publication folder contains unmanaged files: {folder}')


def prepare(app, run, root=ROOT / 'outputs'):
    """Copy the matching video and sidecars as a unit; never alter a source run."""
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', app):
        raise ValueError('Invalid application profile')
    run = Path(run).expanduser().resolve()
    root = Path(root).expanduser().resolve()
    pub = root / PUBLICATION
    if run == pub or pub in run.parents:
        raise ValueError('Select an original render, not an existing publication package')
    paths, duration = check_package(run)
    pub.mkdir(parents=True, exist_ok=True)
    dest = pub / app
    # Stage on the same filesystem and serialize replacements. A failed
    # validation/copy leaves the previous complete package untouched.
    with (pub / '.prepare.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if dest.exists() or dest.is_symlink():
            verify_managed(dest, app)
        with tempfile.TemporaryDirectory(prefix='.prepare-', dir=pub) as tmp:
            stage = Path(tmp) / 'new'
            stage.mkdir()
            hashes = {}
            for path in paths:
                target = stage / path.name
                shutil.copy2(path, target)
                hashes[path.name] = digest(target)
            # Validate the staged bytes, not just the original paths.
            check_package(stage)
            (stage / MANIFEST).write_text(json.dumps({
                'schema': 1, 'app': app, 'source': str(run),
                'duration_seconds': duration, 'sha256': hashes,
            }, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
            backup = Path(tmp) / 'previous'
            if dest.exists():
                dest.rename(backup)
            try:
                stage.rename(dest)
            except BaseException:
                if backup.exists():
                    backup.rename(dest)
                raise
    print(f'[{app}] Publication package: {dest} ({duration:.1f}s; source {run.name})', flush=True)
    return dest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app', nargs='?', choices=(*APPS, 'ixi-history'),
                        help='One app; default: all current apps and the documentary.')
    parser.add_argument('--root', type=Path, default=ROOT / 'outputs',
                        help='Original render root and destination parent (default outputs).')
    parser.add_argument('--run', help='Exact existing run folder name, with one app only.')
    args = parser.parse_args()
    if args.run and (not args.app or Path(args.run).name != args.run or args.run in ('.', '..')):
        parser.error('--run requires one app and a run folder name, not a path.')
    errors = []
    for app in (args.app,) if args.app else (*APPS, 'ixi-history'):
        try:
            run = args.root / app / args.run if args.run else latest_run(args.root, app)
            prepare(app, run, args.root)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as err:
            print(f'[{app}] Not prepared: {err}', flush=True)
            errors.append(app)
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
