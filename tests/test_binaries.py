import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from engine.binaries import resolve_binary
import record_demo


class BinaryDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def exe(self, relative, executable=True):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('#!/bin/sh\nexit 0\n')
        path.chmod(0o755 if executable else 0o644)
        return path

    def test_mtime_beats_version_and_excludes_plugin_bundles(self):
        older_build = self.exe('Lauki-v0.10.0-Linux/Standalone/Lauki')
        newest = self.exe('Lauki-v0.9.9-Linux/Standalone/Lauki')
        os.utime(older_build, (1000, 1000))
        os.utime(newest, (2000, 2000))
        self.exe('Lauki-v99.0.0/Standalone/Lauki', False)
        self.exe('Lauki-v99.0.0/Lauki.vst3/Contents/x86_64-linux/Lauki')
        self.exe('Lauki-v99.0.0/Lauki.lv2/Lauki')
        self.exe('Lauki-v99.0.0/Standalone/Slicer')
        self.exe('Lauki-v99.0.0/Standalone/Lauki.exe')
        self.assertEqual(resolve_binary(self.root, 'Lauki', 'lauki'), newest)

    def test_unversioned_development_build_beats_release(self):
        release = self.exe('v0.3.0/Standalone/SpinDrum')
        development = self.exe('experimental/build/SpinDrum')
        os.utime(release, (1000, 1000))
        os.utime(development, (2000, 2000))
        self.assertEqual(resolve_binary(self.root, 'SpinDrum', 'spindrum'), development)
        os.utime(release, (3000, 3000))
        self.assertEqual(resolve_binary(self.root, 'SpinDrum', 'spindrum'), release)

    def test_timestamp_tie_prefers_standalone_then_numeric_version(self):
        release = self.exe('v0.10.0/Standalone/SpinDrum')
        older = self.exe('v0.9.0/Standalone/SpinDrum')
        prerelease = self.exe('v0.10.0-rc9/Standalone/SpinDrum')
        build = self.exe('v0.11.0/build/SpinDrum')
        for path in (release, older, prerelease, build):
            os.utime(path, (1000, 1000))
        self.assertEqual(resolve_binary(self.root, 'SpinDrum', 'spindrum'), release)

    def test_unversioned_newest_and_explicit_file(self):
        stale = self.exe('old/Standalone/Clinamen')
        latest = self.exe('new/Standalone/Clinamen')
        os.utime(stale, (1000, 1000))
        self.assertEqual(resolve_binary(self.root, 'Clinamen', 'clinamen'), latest)
        self.assertEqual(resolve_binary(stale, 'Clinamen', 'clinamen'), stale)

    def test_version_specific_and_missing(self):
        old = self.exe('v0.3.2/Standalone/Lauki')
        newer = self.exe('v0.4.0/Standalone/Lauki')
        branch = self.exe('test-branch/build/Lauki')
        for path in (newer, branch):
            os.utime(path, (2000000000, 2000000000))
        self.assertEqual(resolve_binary(self.root, 'Lauki', 'lauki-v032'), old)
        with self.assertRaisesRegex(ValueError, 'no executable named Slicer'):
            resolve_binary(self.root, 'Slicer', 'slicer')
        with self.assertRaisesRegex(ValueError, 'version 0.2.0'):
            resolve_binary(self.root, 'SpinDrum', 'spindrum-v02')

    def test_config_app_root_and_override_precedence(self):
        root = self.root
        shared = self.exe('all apps/Lauki/Standalone/Lauki')
        clinamen = self.exe('all apps/Clinamen/Standalone/Clinamen')
        old_shell = self.exe('all apps/Shell/development/Standalone/Shell')
        wire = self.exe('all apps/WireSampler/development/Standalone/WIRESAMPLER')
        specific = self.exe('special/Lauki')
        env = self.exe('env/Lauki')
        explicit = self.exe('explicit/Lauki')
        cfg = root / 'config.local.json'
        cfg.write_text(json.dumps({'apps_root': str(root / 'all apps'),
                                   'lauki': str(root / 'special')}))
        with patch.object(record_demo, 'ROOT', root), patch.dict(os.environ, {}, clear=True):
            self.assertEqual(record_demo.binary_for('lauki', None), specific)
            self.assertEqual(record_demo.binary_for('clinamen', None), clinamen)
            self.assertEqual(record_demo.binary_for('wiresampler', None), wire)
            self.assertEqual(record_demo.binary_for('shell', None), wire)
            cfg.write_text(json.dumps({'apps_root':str(root/'all apps'),'shell':str(old_shell)}))
            self.assertEqual(record_demo.binary_for('wiresampler', None), wire)
            cfg.write_text(json.dumps({'apps_root':str(root/'all apps'),'lauki':str(root/'special')}))
            with patch.dict(os.environ, {'IXI_LAUKI_BIN': str(env.parent)}):
                self.assertEqual(record_demo.binary_for('lauki', None), env)
                self.assertEqual(record_demo.binary_for('lauki', str(explicit)), explicit)
            cfg.write_text(json.dumps({'apps_root': str(root / 'all apps')}))
            self.assertEqual(record_demo.binary_for('lauki', None), shared)


if __name__ == '__main__':
    unittest.main()
