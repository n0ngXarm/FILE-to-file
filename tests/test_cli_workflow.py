import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image


class CliWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='filetofile-cli-')
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.project=Path(__file__).resolve().parent.parent
        self.source=self.root/'selected.png'
        Image.new('RGB',(40,20),'red').save(self.source)
        self.env=dict(os.environ,PATH='/usr/bin:/bin',PYTHONDONTWRITEBYTECODE='1',
                      FILE_TO_FILE_HOME=str(self.project),
                      FILE_TO_FILE_PYTHON=sys.executable,
                      DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent/filetofile-test')
        for key in ('DISPLAY','WAYLAND_DISPLAY','NAUTILUS_SCRIPT_SELECTED_FILE_PATHS'):
            self.env.pop(key,None)

    def test_headless_auto_does_not_report_success(self):
        before=set(self.root.iterdir())
        result=subprocess.run([sys.executable,'-B','-m','core.auto_convert','auto',str(self.source)],
                              env=self.env,cwd=self.project,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0,result.stderr)
        self.assertEqual(set(self.root.iterdir()),before)

    def test_explicit_argv_takes_priority_over_multiline_nautilus_environment(self):
        # Newlines are valid in file names; argv preserves the exact name while
        # Nautilus's newline-separated environment variable cannot represent it.
        special=self.root/'line\nbreak.png'
        Image.new('RGB',(40,20),'blue').save(special)
        self.env['NAUTILUS_SCRIPT_SELECTED_FILE_PATHS']=str(special)+'\n'
        result=subprocess.run(['bash',str(self.project/'scripts/run_action.sh'),
                               'core.image_converter','to_jpg',str(special)],
                              env=self.env,cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        with Image.open(special.with_suffix('.jpg')) as image:
            self.assertEqual(image.format,'JPEG')

    def test_runner_loads_own_modules_and_preserves_relative_input_paths(self):
        shadow=self.root/'core'
        shadow.mkdir()
        (shadow/'__init__.py').write_text('raise RuntimeError("wrong core package loaded")')
        result=subprocess.run(['bash',str(self.project/'scripts/run_action.sh'),
                               'core.image_converter','to_jpg',self.source.name],
                              env=self.env,cwd=self.root,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        with Image.open(self.source.with_suffix('.jpg')) as image:
            self.assertEqual(image.format,'JPEG')

    def test_all_engine_clis_return_failure_for_corrupt_inputs(self):
        for name,action in [('image_converter','to_jpg'),('video_audio','to_mp3'),
                            ('gif_converter','gif_to_mp4'),('pdf_doc','pdf_to_png')]:
            with self.subTest(module=name):
                bad=self.root/(name+'.bad')
                bad.write_bytes(b'corrupt input bytes')
                before=set(self.root.iterdir())
                result=subprocess.run([sys.executable,'-B','-m','core.'+name,action,str(bad)],
                                      env=self.env,cwd=self.project,capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(set(self.root.iterdir()),before)
                self.assertEqual(bad.read_bytes(),b'corrupt input bytes')


if __name__=='__main__':
    unittest.main()
