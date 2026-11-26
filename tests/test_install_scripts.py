import importlib.util
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class InstallerRegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='filetofile-installer-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / 'project'
        self.project.mkdir()
        (self.project/'scripts').mkdir()
        (self.project/'scripts/FILE-to-file').write_text('#!/bin/sh\nexit 0\n')
        (self.project/'scripts/run_action.sh').write_text('#!/bin/sh\nexit 0\n')
        (self.project/'requirements.txt').write_text('Pillow\n')
        self.fake_bin = self.root/'bin'
        self.fake_bin.mkdir()
        # Intercept every install command; no package manager or network is used.
        python = self.fake_bin/'python3'
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$FILETOFILE_COMMAND_LOG"\nexit "${FILETOFILE_FAKE_PYTHON_EXIT:-0}"\n')
        python.chmod(0o755)
        (self.fake_bin/'notify-send').write_text('#!/bin/sh\nexit 0\n')
        (self.fake_bin/'notify-send').chmod(0o755)
        self.command_log = self.root/'commands.log'
        self.env = dict(os.environ, PATH=str(self.fake_bin)+':/usr/bin:/bin',
                        FILETOFILE_COMMAND_LOG=str(self.command_log))
        # Redirect only the fixture script's app-specific paths. Keep HOME intact.
        for name in ('install.sh', 'uninstall.sh'):
            text = Path(name).read_text().replace('${HOME}/.config', str(self.root/'config'))
            text = text.replace('${HOME}/.local/share', str(self.root/'share'))
            (self.project/name).write_text(text)

    def test_installer_does_not_silently_install_dependencies(self):
        result = subprocess.run(['bash', str(self.project/'install.sh')], env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.command_log.read_text()
        self.assertNotIn('-m pip install', calls)

    def test_installer_stops_if_required_python_dependency_is_missing(self):
        self.env['FILETOFILE_FAKE_PYTHON_EXIT'] = '1'
        result = subprocess.run(['bash', str(self.project/'install.sh')], env=self.env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root/'share/nautilus/scripts/FILE-to-file').exists())

    def test_uninstaller_handles_legacy_directory_without_rm_error(self):
        legacy = self.root/'share/nautilus/scripts/FILE-to-file'
        legacy.mkdir(parents=True)
        (legacy/'old-script').write_text('old')
        result = subprocess.run(['bash', str(self.project/'uninstall.sh')], env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        self.assertFalse(legacy.exists())

    def test_generator_creates_current_launcher_name(self):
        spec = importlib.util.spec_from_file_location('script_generator', 'scripts/generate_scripts.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with patch.object(module, 'BASE_DIR', self.root/'generated'):
            module.BASE_DIR.mkdir()
            module.generate()
        self.assertTrue((self.root/'generated/FILE-to-file').is_file())


if __name__ == '__main__':
    unittest.main()
