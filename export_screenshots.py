#!/usr/bin/env python3
"""Bundle original GUI scene PNGs from completed local ixi demos, never video frames."""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
# Selected after the recorded gestures, not during startup, setup, dialogs or outro.
# Each profile has a separate landscape and portrait scene sequence.
PLANS = {
    'lauki': (('04-space', '05-gaps', '10-resample', '11-listen'),
              ('02-layers', '03-space', '04-gaps', '05-listen')),
    'slicer': (('05-white', '07-grey', '09-layers', '13-field'),
               ('03-start', '05-pitch', '06-auto', '07-listen')),
    'spindrum': (('04-seven', '06-turn', '12-four', '13-field'),
                 ('02-cycles', '03-phase', '04-space', '05-turn')),
    'stocksynth': (('04-proximity', '05-position', '07-stutter', '09-auto'),
                   ('02-mic', '03-near', '04-range', '05-auto')),
    'grainbox': (('04-density', '06-random', '11-two-spaces', '13-field'),
                 ('02-density', '03-position', '05-second-space', '06-clouds')),
    'clinamen': (('04-proximity', '06-vectors', '07-plate', '08-swerve'),
                 ('03-proximity', '04-vectors', '05-swerve', '06-listen')),
    'fishtank': (('04-population', '06-colour', '07-trails', '14-listen'),
                 ('02-resonances', '03-motion', '04-trails', '05-listen')),
    'ixilang': (('05-melody', '06-concrete', '09-effects', '12-listen'),
                ('02-cycles', '03-melody', '04-rewrite', '05-future')),
    'txalaparta': (('05-score', '07-style', '09-intention', '10-memory'),
                   ('03-score', '05-style', '07-intention', '08-memory')),
}
NAMES = dict(zip(PLANS, ('Lauki', 'Slicer', 'SpinDrum', 'StockSynth', 'GrainBox',
                          'Clinamen', 'FishTank', 'ixi lang', 'Txalaparta')))


def png_size(data):
    if len(data) < 33 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('Not a PNG image')
    width, height = struct.unpack('>II', data[16:24])
    if not width or not height:
        raise ValueError('Invalid PNG dimensions')
    return width, height


def crop_for(diag, size):
    """Use only recorded geometry; old native root PNGs may retain desktop margins."""
    path = diag / 'capture-geometry.json'
    if path.is_file():
        x, y, w, h = json.loads(path.read_text())['rect']
    else:
        for name in ('mobile-capture.json', 'windowed-capture.json'):
            path = diag / name
            if path.is_file():
                info = json.loads(path.read_text())
                if tuple(info['screen']) != size:
                    raise ValueError('Screenshot does not match calibrated desktop geometry')
                x, y = info['origin']
                w, h = info['viewport']
                break
        else:
            return None
    if not all(type(v) is int for v in (x, y, w, h)) or min(x, y) < 0 or min(w, h) <= 0 or x+w > size[0] or y+h > size[1]:
        raise ValueError('Recorded crop outside original screenshot')
    return x, y, w, h


def image_bytes(path):
    data = path.read_bytes()
    size = png_size(data)
    rect = crop_for(path.parent, size)
    if rect is None or rect == (0, 0, *size):
        subprocess.run(['convert', str(path), 'null:'], check=True, capture_output=True)
        return data, size, rect
    x, y, w, h = rect
    # Lossless original pixels, with no interpolated enlargement or JPEG pass.
    result = subprocess.run(['convert', str(path), '-crop', f'{w}x{h}+{x}+{y}',
                             '+repage', 'png:-'], check=True, capture_output=True).stdout
    if png_size(result) != (w, h):
        raise ValueError('Unexpected dimensions after cropping')
    return result, size, rect


def candidates(root, app):
    # Prefer newest completed run with curated scenes, using either orientation.
    found = []
    for portrait in (False, True):
        base = root / 'vertical' / app if portrait else root / app
        video_name = NAMES[app] + ('-vertical.mp4' if portrait else '-demo-hybrid.mp4')
        for video in base.glob('*/' + video_name):
            diag = video.parent / 'diagnostics'
            plan = PLANS[app][int(portrait)]
            available = tuple(scene for scene in plan if (diag / (scene+'.png')).is_file())
            if video.is_file() and available:
                found.append((len(available), video.stat().st_mtime, diag, available, portrait))
    return sorted(found, reverse=True)


def collect(root, destination, apps):
    root, destination = Path(root), Path(destination)
    if destination.exists():
        raise FileExistsError(f'Refusing to overwrite {destination}')
    destination.parent.mkdir(parents=True, exist_ok=True)
    report = {'source': 'Original lossless X11 scene screenshots; no video frames or thumbnails',
              'apps': {}, 'missing': []}
    # Finish the archive before moving it into place.
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staged = Path(tmp) / 'screenshots.zip'
        with zipfile.ZipFile(staged, 'w', compression=zipfile.ZIP_STORED) as archive:
            for app in apps:
                chosen = None
                errors = []
                for _, _, diag, plan, portrait in candidates(root, app):
                    try:
                        images = []
                        seen = set()
                        for scene in plan:
                            data, original, rect = image_bytes(diag / (scene+'.png'))
                            digest = hashlib.sha256(data).digest()
                            if digest in seen:
                                continue
                            seen.add(digest)
                            images.append((scene, data, original, rect))
                        if not images:
                            raise ValueError('No valid original scene PNGs')
                        chosen = (diag, portrait, images)
                        break
                    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as err:
                        errors.append(str(err))
                if chosen is None:
                    report['missing'].append(app)
                    print(f'{app}: no usable completed run with curated PNGs' +
                          (f' ({errors[-1]})' if errors else ''))
                    continue
                diag, portrait, images = chosen
                entries = []
                for index, (scene, data, original, rect) in enumerate(images, 1):
                    name = f'{app}/{index:02d}-{scene[3:]}.png'
                    archive.writestr(name, data)
                    entries.append({'file': name, 'size': png_size(data),
                                    'original_size': original, 'crop': rect, 'scene': scene})
                report['apps'][app] = {'run': str(diag.parent.relative_to(root)),
                                       'portrait': portrait, 'images': entries,
                                       'requested_scenes': list(PLANS[app][int(portrait)])}
                print(f'{app}: {len(entries)} original PNGs' +
                      (' (some planned scenes missing or identical)' if len(entries) < 4 else ''))
            if not report['apps']:
                raise ValueError('No original scene screenshots found. Record the missing apps first.')
            archive.writestr('manifest.json', json.dumps(report, indent=2)+'\n')
        # Hard-link rather than overwrite if a concurrent invocation created the ZIP.
        destination.hardlink_to(staged)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT/'outputs', help='Local recording output root')
    parser.add_argument('--output', type=Path, help='New ZIP filename (never overwritten)')
    parser.add_argument('--apps', nargs='+', choices=tuple(PLANS), default=list(PLANS))
    args = parser.parse_args()
    output = args.output or args.root / ('ixi-screenshots-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.zip')
    try:
        report = collect(args.root.expanduser().resolve(), output.expanduser().resolve(), dict.fromkeys(args.apps))
    except (ValueError, OSError, subprocess.CalledProcessError) as err:
        parser.exit(1, f'{err}\n')
    print(f'ZIP: {output}')
    if report['missing']:
        print('Missing apps: '+', '.join(report['missing']))
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
