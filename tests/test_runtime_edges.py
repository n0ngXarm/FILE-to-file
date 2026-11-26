import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from core import auto_convert, gif_converter, image_converter, ui_dialog, video_audio


class RuntimeEdgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='filetofile-edge-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_failed_media_conversion_removes_partial_output_and_keeps_reason(self):
        source = self.root/'input.wav'
        source.write_bytes(b'input audio')
        def fail(command, **kwargs):
            Path(command[-1]).write_bytes(b'incomplete')
            raise subprocess.CalledProcessError(1, command, stderr=b'decoder failed')
        with patch('subprocess.run', side_effect=fail):
            with self.assertRaises(Exception) as raised:
                video_audio.audio_to_format(str(source),'mp3')
        self.assertIn('decoder failed',str(raised.exception))
        self.assertFalse(source.with_suffix('.mp3').exists())
        self.assertEqual(source.read_bytes(),b'input audio')

    def test_svg_suffix_does_not_copy_raster_bytes_as_svg(self):
        source = self.root/'misnamed.svg'
        Image.new('RGB',(20,10),'blue').save(source,'PNG')
        output = image_converter.convert_image(str(source),'svg')
        self.assertTrue(Path(output).read_bytes().startswith(b'<svg'))

    def test_svg_uses_cairo_when_imagemagick_fails(self):
        source = self.root/'vector.svg'
        source.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="20" height="10"/>')
        def cairo(**kwargs):
            Image.new('RGB',(20,10),'blue').save(kwargs['write_to'],'PNG')
        with patch('core.image_converter.shutil.which',return_value='/usr/bin/magick'), \
                patch('subprocess.run',side_effect=subprocess.CalledProcessError(1,['magick'],stderr=b'no SVG delegate')), \
                patch.dict(sys.modules,{'cairosvg':types.SimpleNamespace(svg2png=cairo)}):
            output = image_converter.svg_to_png(str(source))
        with Image.open(output) as image:
            self.assertEqual(image.format,'PNG')

    def test_heic_tries_next_decoder_if_first_one_fails(self):
        source = self.root/'camera.heic'
        source.write_bytes(b'\x00\x00\x00\x18ftypheic'+b'\x00'*32)
        def run(command,**kwargs):
            if 'magick' in command[0]:
                raise subprocess.CalledProcessError(1,command,stderr=b'no HEIC delegate')
            Image.new('RGBA',(20,10),'blue').save(command[-1],'PNG')
            return subprocess.CompletedProcess(command,0)
        def which(name):
            return '/usr/bin/'+name if name in ('magick','ffmpeg') else None
        with patch.dict(sys.modules,{'pillow_heif':None}), \
                patch('core.image_converter.shutil.which',side_effect=which), \
                patch('subprocess.run',side_effect=run):
            output = image_converter.heic_to_format(str(source),'jpg')
        with Image.open(output) as image:
            self.assertEqual(image.format,'JPEG')

    def test_fallback_dialog_escapes_filename_markup(self):
        captured=[]
        def run(command,**kwargs):
            captured.extend(command)
            return subprocess.CompletedProcess(command,0,'JPG\n')
        with patch.dict(os.environ,{'DISPLAY':':test'}), \
                patch('core.ui_dialog.shutil.which',return_value='/usr/bin/zenity'), \
                patch('core.ui_dialog.subprocess.run',side_effect=run):
            ui_dialog.show_fallback_zenity_dialog({'desc':'PDF & image'},
                [('jpg','JPG','core.pdf_doc','pdf_to_jpg')], 'A&B <copy>.pdf')
        text=next(x for x in captured if x.startswith('--text='))
        self.assertIn('A&amp;B &lt;copy&gt;.pdf',text)
        self.assertIn('PDF &amp; image',text)

    def test_gtk_callback_failure_is_not_mistaken_for_cancel(self):
        class Application:
            def __init__(self,**kwargs):
                pass
            def quit(self):
                pass
            def run(self,args):
                # PyGObject logs callback exceptions instead of propagating them.
                try:
                    self.do_activate()
                except Exception:
                    pass
        def bad_window(**kwargs):
            raise RuntimeError('GTK constructor failed')
        Gtk=types.SimpleNamespace(init_check=lambda:True)
        Adw=types.SimpleNamespace(Application=Application, ApplicationWindow=bad_window)
        Gio=types.SimpleNamespace(ApplicationFlags=types.SimpleNamespace(FLAGS_NONE=0))
        fake_gi=types.SimpleNamespace(require_version=lambda *args:None)
        repository=types.SimpleNamespace(Gtk=Gtk,Adw=Adw,Gio=Gio)
        with patch.dict(os.environ,{'DISPLAY':':test'}), \
                patch.dict(sys.modules,{'gi':fake_gi,'gi.repository':repository}):
            handled,choice=ui_dialog.show_modern_adwaita_dialog({'desc':'PNG'},
                [('jpg','JPG','core.image_converter','to_jpg')],'test.png')
        self.assertFalse(handled)
        self.assertIsNone(choice)

    def test_apng_batch_options_have_unique_format_keys(self):
        files=[]
        for index in range(2):
            source=self.root/f'animated{index}.png'
            frames=[Image.new('RGBA',(20,10),color) for color in ('red','blue')]
            try:
                frames[0].save(source,save_all=True,append_images=frames[1:],duration=100,loop=0)
            finally:
                for frame in frames:
                    frame.close()
            files.append(str(source))
        captured=[]
        def choose(info,options,name):
            captured.extend(options)
            return None
        with patch.object(auto_convert,'select_target_format',side_effect=choose):
            auto_convert.auto_convert_files(files)
        self.assertTrue(any(o[3]=='apng_to_gif' for o in captured))
        self.assertEqual(len(captured),len({o[0] for o in captured}))

    def test_video_to_gif_does_not_enlarge_small_video(self):
        source=self.root/'small.mp4'
        subprocess.run(['ffmpeg','-y','-f','lavfi','-i','testsrc=duration=0.4:size=40x20:rate=10',
                        '-c:v','libx264',str(source)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        output=gif_converter.video_to_gif(str(source))
        with Image.open(output) as image:
            self.assertEqual(image.size,(40,20))


if __name__ == '__main__':
    unittest.main()
