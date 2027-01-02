"""Resolve a native standalone from a file or a directory of releases."""
from pathlib import Path
import os
import re

# Compatibility profiles target older interfaces; don't silently use a newer
# release just because it has the same executable name.
LEGACY_VERSIONS = {
    'spindrum-v02': (0, 2, 0), 'lauki-v032': (0, 3, 2),
    'slicer-v041': (0, 4, 1), 'stocksynth-v021': (0, 2, 1),
    'grainbox-v01': (0, 1, 0),
}
_VERSION = re.compile(
    r'(?<![\d.])v?(\d+)\.(\d+)(?:\.(\d+))?'
    r'(?:[-_.]?(alpha|beta|rc|pre|dev)[-_.]?(\d*)?)?(?![\d.])', re.I)
_PLUGIN_SUFFIXES = ('.vst', '.vst3', '.lv2', '.component', '.clap', '.app')


def release_version(path, root):
    """Use the nearest versioned ancestor, not a version above the search root."""
    for part in reversed((root.name, *path.relative_to(root).parts[:-1])):
        match = _VERSION.search(part)
        if match:
            a, b, c, pre, serial = match.groups()
            stage = {'dev': 0, 'alpha': 1, 'beta': 2, 'pre': 3, 'rc': 4}
            return (int(a), int(b), int(c or 0),
                    stage[pre.lower()] if pre else 5, int(serial or 0))
    return (-1, -1, -1, -1, -1)


def resolve_binary(value, app_name, profile_name):
    """Keep explicit file paths; recursively discover executables in directories.

    Prefer the most recently modified executable, including unversioned
    development builds. On equal timestamps, prefer Standalone directories
    and then the highest numeric version. Never launch a
    plug-in bundle or non-executable file. Explicit file paths remain an escape
    hatch for development builds and custom filenames.
    """
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        return path
    names = (app_name,) if isinstance(app_name,str) else tuple(app_name)
    candidates = []
    for dirname, dirs, files in os.walk(path, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.')
                         and d != '__MACOSX'
                         and not d.lower().endswith(_PLUGIN_SUFFIXES))
        for filename in files:
            if filename not in names:
                continue
            candidate = Path(dirname) / filename
            if not candidate.is_file() or not os.access(candidate, os.X_OK):
                continue
            # A symlink to a plug-in is not a standalone either.
            resolved = candidate.resolve()
            if any(part.lower().endswith(_PLUGIN_SUFFIXES) for part in resolved.parts[:-1]):
                continue
            version = release_version(candidate, path)
            required = LEGACY_VERSIONS.get(profile_name)
            if required and version[:3] != required:
                continue
            standalone = any(part.lower() == 'standalone'
                             for part in (path.name, *candidate.relative_to(path).parts[:-1]))
            try:
                modified = candidate.stat().st_mtime_ns
            except OSError:
                continue
            candidates.append((modified, standalone, version, str(candidate), candidate))
    if not candidates:
        requirement = LEGACY_VERSIONS.get(profile_name)
        extra = (f' in a version {".".join(map(str, requirement))} directory'
                 ' (or specify the exact executable)' if requirement else '')
        raise ValueError(f'{profile_name}: no executable named {app_name} found inside {path}{extra}.')
    selected = max(candidates)[-1]
    print(f'[{profile_name}] Found {len(candidates)} executable(s) in {path}; using {selected}',
          flush=True)
    return selected.resolve()
