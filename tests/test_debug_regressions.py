import base64
import importlib
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image
from core import auto_convert, gif_converter, image_converter, pdf_doc


class DebugRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='filetofile-regression-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.image = self.root / 'รูป ทดสอบ.png'
        Image.new('RGB', (40, 20), 'red').save(self.image)
        self.svg = self.root / 'vector.svg'
        self.svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20"><rect width="40" height="20" fill="red"/></svg>')

    def fake_cairo(self, **kwargs):
        Image.new('RGBA', (40, 20), 'red').save(kwargs['write_to'], 'PNG')

    def test_runner_does_not_treat_module_and_action_as_files(self):
        fake_bin = self.root / 'bin'
        fake_bin.mkdir()
        executable = fake_bin / 'python3'
        executable.write_text('#!/usr/bin/python3\nimport os,sys,json\nopen(os.environ["FILETOFILE_CAPTURE"],"w").write(json.dumps(sys.argv[1:]))\n')
        executable.chmod(0o755)
        capture = self.root / 'args.json'
        env = dict(os.environ, PATH=str(fake_bin)+':/usr/bin:/bin',
                   FILE_TO_FILE_HOME=str(Path.cwd()), FILETOFILE_CAPTURE=str(capture))
        env.pop('NAUTILUS_SCRIPT_SELECTED_FILE_PATHS', None)
        subprocess.run(['bash', 'scripts/run_action.sh', 'core.image_converter', 'to_jpg', str(self.image)], env=env, check=True)
        self.assertEqual(json.loads(capture.read_text()),
                         ['-m', 'core.image_converter', 'to_jpg', str(self.image)])

    def test_mime_wins_over_wrong_extension(self):
        wrong = self.root / 'actually-image.pdf'
        wrong.write_bytes(self.image.read_bytes())
        self.assertEqual(auto_convert.detect_file_type(str(wrong))['category'], 'image')

    def test_epub_menu_routes_to_epub_converter(self):
        self.assertEqual(auto_convert.get_options_for_category('epub')[0][3], 'epub_to_pdf')

    def test_gif_menu_exposes_existing_animation_actions(self):
        # A GIF should offer conversion to MP4/APNG, rather than just still images.
        info = {'category': 'image', 'ext': 'gif', 'mime': 'image/gif', 'desc': 'GIF'}
        fake = self.root / 'animated.gif'
        Image.new('RGB', (20, 20), 'red').save(fake, 'GIF')
        choices = []
        def choose(file_info, options, name):
            choices.extend(options)
            return None
        with patch.object(auto_convert, 'select_target_format', side_effect=choose):
            auto_convert.auto_convert_files([str(fake)])
        self.assertTrue(any(o[3] == 'gif_to_mp4' for o in choices))

    def test_auto_convert_propagates_child_failure(self):
        selected = next(o for o in auto_convert.get_options_for_category('image') if o[0] == 'jpg')
        with patch.object(auto_convert, 'select_target_format', return_value=selected), \
                patch.object(auto_convert.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1)) as run, \
                patch.object(auto_convert, 'detect_file_type', return_value={'category':'image'}), \
                patch.object(auto_convert, 'send_notification'), patch.object(auto_convert, 'show_error_dialog'):
            self.assertEqual(auto_convert.auto_convert_files([str(self.image)]), 1)
            run.assert_called_once()

    def test_incompatible_batch_does_not_start_conversion(self):
        pdf = self.root / 'document.pdf'
        Image.new('RGB', (10, 10)).save(pdf, 'PDF')
        with patch.object(auto_convert, 'select_target_format', return_value=('png', 'PNG', 'core.image_converter', 'to_png')) as choice, \
                patch.object(auto_convert, 'send_notification'), patch.object(auto_convert, 'show_error_dialog'):
            self.assertEqual(auto_convert.auto_convert_files([str(self.image), str(pdf)]), 1)
            choice.assert_not_called()

    def test_all_modules_fail_for_missing_files(self):
        for name in ('image_converter', 'video_audio', 'gif_converter', 'pdf_doc'):
            with self.subTest(module=name):
                module = importlib.import_module('core.'+name)
                action = {'image_converter':'to_jpg', 'video_audio':'to_mp3',
                          'gif_converter':'gif_to_mp4', 'pdf_doc':'pdf_to_png'}[name]
                with patch.object(sys, 'argv', [name, action, str(self.root/'missing.file')]), \
                        patch.object(module, 'send_notification'), patch.object(module, 'show_error_dialog'):
                    with self.assertRaises(SystemExit) as raised:
                        module.main()
                    self.assertNotEqual(raised.exception.code, 0)

    def test_unknown_actions_do_not_run_default_converters(self):
        for name in ('gif_converter', 'pdf_doc'):
            with self.subTest(module=name):
                module = importlib.import_module('core.'+name)
                target = 'video_to_gif' if name == 'gif_converter' else 'office_to_pdf'
                with patch.object(sys, 'argv', [name, 'typo', str(self.image)]), \
                        patch.object(module, target, return_value=str(self.image)) as converter, \
                        patch.object(module, 'send_notification'), patch.object(module, 'show_error_dialog'):
                    with self.assertRaises(SystemExit) as raised:
                        module.main()
                    self.assertNotEqual(raised.exception.code, 0)
                    converter.assert_not_called()

    def test_image_conversion_honors_exif_orientation(self):
        oriented = self.root / 'rotated.jpg'
        exif = Image.Exif()
        exif[274] = 6
        Image.new('RGB', (40, 20), 'red').save(oriented, exif=exif)
        output = image_converter.convert_image(str(oriented), 'png')
        with Image.open(output) as result:
            self.assertEqual(result.size, (20, 40))

    def test_svg_to_jpg_cairo_fallback_is_real_jpeg(self):
        with patch('core.image_converter.shutil.which', return_value=None), \
                patch.dict(sys.modules, {'cairosvg': types.SimpleNamespace(svg2png=self.fake_cairo)}):
            output = image_converter.convert_image(str(self.svg), 'jpg')
        with Image.open(output) as result:
            self.assertEqual(result.format, 'JPEG')

    def test_svg_to_png_preserves_existing_file(self):
        target = self.svg.with_suffix('.png')
        target.write_bytes(b'keep existing PNG')
        with patch('core.image_converter.shutil.which', return_value=None), \
                patch.dict(sys.modules, {'cairosvg': types.SimpleNamespace(svg2png=self.fake_cairo)}):
            output = image_converter.svg_to_png(str(self.svg))
        self.assertNotEqual(Path(output), target)
        self.assertEqual(target.read_bytes(), b'keep existing PNG')

    def test_svg_embedding_contains_actual_png_bytes(self):
        jpg = self.root / 'photo.jpg'
        Image.new('RGB', (40, 20), 'red').save(jpg)
        with patch('core.image_converter.shutil.which', return_value=None):
            output = image_converter.png_to_svg(str(jpg))
        tree = ET.parse(output)
        element = tree.find('{http://www.w3.org/2000/svg}image')
        href = element.attrib['{http://www.w3.org/1999/xlink}href']
        self.assertTrue(base64.b64decode(href.split(',',1)[1]).startswith(b'\x89PNG\r\n\x1a\n'))

    def test_vectorization_does_not_delete_existing_pnm(self):
        target = self.image.with_suffix('.pnm')
        target.write_bytes(b'keep unrelated PNM')
        with patch('core.image_converter.shutil.which', return_value='/usr/bin/potrace'), \
                patch('subprocess.run', side_effect=RuntimeError('trace failed')):
            image_converter.png_to_svg(str(self.image))
        self.assertTrue(target.exists())
        self.assertEqual(target.read_bytes(), b'keep unrelated PNM')

    def test_heic_preserves_existing_jpg(self):
        # Exercise pillow-heif branch without requiring an optional codec.
        heic = self.root / 'photo.heic'
        heic.write_bytes(self.image.read_bytes())
        target = heic.with_suffix('.jpg')
        target.write_bytes(b'keep existing JPG')
        with patch.dict(sys.modules, {'pillow_heif': types.SimpleNamespace(register_heif_opener=lambda: None)}):
            output = image_converter.heic_to_format(str(heic), 'jpg')
        self.assertNotEqual(Path(output), target)
        self.assertEqual(target.read_bytes(), b'keep existing JPG')

    def test_gif_to_apng_preserves_existing_png(self):
        gif = self.root / 'animation.gif'
        frames = [Image.new('RGB', (20, 20), color) for color in ('red', 'blue')]
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=100, loop=0)
        target = gif.with_suffix('.png')
        target.write_bytes(b'keep existing PNG')
        def fake_run(command, **kwargs):
            frames[0].save(command[-1], format='PNG', save_all=True,
                           append_images=frames[1:], duration=100, loop=0)
            return subprocess.CompletedProcess(command,0)
        with patch('core.gif_converter.subprocess.run', side_effect=fake_run):
            output = gif_converter.gif_to_apng(str(gif))
        self.assertNotEqual(Path(output), target)
        self.assertEqual(target.read_bytes(), b'keep existing PNG')
        for frame in frames:
            frame.close()

    def test_merges_do_not_silently_skip_bad_inputs(self):
        for converter in (pdf_doc.images_to_pdf, gif_converter.images_to_gif):
            with self.subTest(converter=converter.__name__):
                with self.assertRaises((OSError, ValueError, RuntimeError)):
                    converter([str(self.image), str(self.root/'missing.png')])

    def test_office_conversion_does_not_return_nonexistent_output(self):
        document = self.root/'notes.txt'
        document.write_text('text')
        with patch('core.pdf_doc.shutil.which', return_value='/usr/bin/libreoffice'), \
                patch('core.pdf_doc.subprocess.run', return_value=subprocess.CompletedProcess([],0)):
            with self.assertRaisesRegex(RuntimeError, 'ผลลัพธ์|output'):
                pdf_doc.office_to_pdf(str(document))

    def test_office_conversion_preserves_existing_pdf(self):
        document = self.root/'notes.txt'
        document.write_text('text')
        target = document.with_suffix('.pdf')
        target.write_bytes(b'keep existing PDF')
        def fake_run(command, **kwargs):
            outdir = Path(command[command.index('--outdir')+1])
            Image.new('RGB',(10,10)).save(outdir/'notes.pdf', 'PDF')
            return subprocess.CompletedProcess(command,0)
        with patch('core.pdf_doc.shutil.which', return_value='/usr/bin/libreoffice'), \
                patch('core.pdf_doc.subprocess.run', side_effect=fake_run):
            output = pdf_doc.office_to_pdf(str(document))
        self.assertNotEqual(Path(output), target)
        self.assertEqual(target.read_bytes(), b'keep existing PDF')

    def test_pdf_docx_missing_backend_is_explicit(self):
        document = self.root/'document.pdf'
        Image.new('RGB',(10,10)).save(document, 'PDF')
        with patch.dict(sys.modules, {'pdf2docx':None}), \
                patch('core.pdf_doc.shutil.which', return_value='/usr/bin/libreoffice'), \
                patch('core.pdf_doc.subprocess.run', return_value=subprocess.CompletedProcess([],0)):
            with self.assertRaisesRegex(RuntimeError, 'pdf2docx|ผลลัพธ์'):
                pdf_doc.pdf_to_docx(str(document))

    def test_pdf_docx_closes_converter_after_failure(self):
        converter = Mock()
        converter.convert.side_effect = RuntimeError('bad PDF')
        with patch.dict(sys.modules, {'pdf2docx':types.SimpleNamespace(Converter=Mock(return_value=converter))}), \
                patch('core.pdf_doc.shutil.which', return_value=None):
            with self.assertRaises(RuntimeError):
                pdf_doc.pdf_to_docx(str(self.root/'bad.pdf'))
        converter.close.assert_called_once()

    def test_pdf_to_epub_does_not_use_pandoc_pdf_reader(self):
        def which(name):
            return '/usr/bin/pandoc' if name == 'pandoc' else None
        with patch('core.pdf_doc.shutil.which', side_effect=which), \
                patch('core.pdf_doc.subprocess.run', return_value=subprocess.CompletedProcess([],0)) as run:
            with self.assertRaises(RuntimeError):
                pdf_doc.pdf_to_epub(str(self.root/'document.pdf'))
            run.assert_not_called()

    def test_epub_does_not_fall_through_to_unsupported_office(self):
        def which(name):
            return '/usr/bin/libreoffice' if name == 'libreoffice' else None
        with patch('core.pdf_doc.shutil.which', side_effect=which), \
                patch.object(pdf_doc, 'office_to_pdf', return_value='fake.pdf') as convert:
            with self.assertRaises(RuntimeError):
                pdf_doc.epub_to_pdf(str(self.root/'book.epub'))
            convert.assert_not_called()


if __name__ == '__main__':
    unittest.main()
