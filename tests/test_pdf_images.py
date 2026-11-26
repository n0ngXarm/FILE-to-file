import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from core.pdf_doc import pdf_to_images
from core.ui_dialog import show_fallback_zenity_dialog


class PdfImageRegressionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / 'เอกสาร ทดสอบ.pdf'
        # 2 x 1 inches; expect 600 x 300 pixels at the default 300 DPI.
        Image.new('RGB', (1200, 600), 'white').save(
            self.source, 'PDF', resolution=600)

    def render_with_poppler(self, fmt='jpg', **kwargs):
        with patch.dict(sys.modules, {'pymupdf': None}):
            return pdf_to_images(str(self.source), fmt, **kwargs)

    def test_requested_jpg_is_really_jpeg(self):
        outputs = self.render_with_poppler()
        self.assertEqual(len(outputs), 1)
        with Image.open(outputs[0]) as image:
            self.assertEqual(image.format, 'JPEG')
        self.assertEqual(Path(outputs[0]).suffix, '.jpg')

    def test_default_resolution_is_300_dpi(self):
        outputs = self.render_with_poppler('png')
        with Image.open(outputs[0]) as image:
            self.assertEqual(image.size, (600, 300))

    def test_repeat_preserves_previous_files_and_returns_only_new_outputs(self):
        unrelated = self.root / f'{self.source.stem}_page_notes.txt'
        unrelated.write_text('keep me')
        first = self.render_with_poppler()
        original = {p: Path(p).read_bytes() for p in first}
        second = self.render_with_poppler()
        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)
        self.assertTrue(set(first).isdisjoint(second))
        for name, data in original.items():
            self.assertEqual(Path(name).read_bytes(), data)
        self.assertEqual(unrelated.read_text(), 'keep me')

    def test_jpeg_alias(self):
        outputs = self.render_with_poppler('jpeg', dpi=72)
        with Image.open(outputs[0]) as image:
            self.assertEqual(image.format, 'JPEG')
            self.assertEqual(image.size, (144, 72))

    def test_multiple_pages_keep_numeric_order(self):
        frames = [Image.new('RGB', (24, 24), (i * 20, 0, 0))
                  for i in range(12)]
        try:
            frames[0].save(self.source, 'PDF', resolution=72,
                           save_all=True, append_images=frames[1:])
        finally:
            for frame in frames:
                frame.close()
        outputs = self.render_with_poppler(dpi=72)
        self.assertEqual(len(outputs), 12)
        for index, output in enumerate(outputs, start=1):
            self.assertEqual(Path(output).name,
                             f'{self.source.stem}_page_{index}.jpg')
            with Image.open(output) as image:
                self.assertEqual(image.format, 'JPEG')
                self.assertLess(abs(image.getpixel((12, 12))[0] - (index - 1) * 20), 5)

    def test_failed_conversion_has_nonzero_exit(self):
        from core import pdf_doc
        with patch.object(sys, 'argv', ['pdf_doc', 'pdf_to_jpg', str(self.source)]), \
                patch.object(pdf_doc, 'pdf_to_images', side_effect=RuntimeError('bad PDF')), \
                patch.object(pdf_doc, 'send_notification'), \
                patch.object(pdf_doc, 'show_error_dialog'):
            with self.assertRaises(SystemExit) as raised:
                pdf_doc.main()
        self.assertNotEqual(raised.exception.code, 0)


class FormatSelectionRegressionTests(unittest.TestCase):
    options = [('png', 'PNG', 'core.pdf_doc', 'pdf_to_png'),
               ('jpg', 'JPG', 'core.pdf_doc', 'pdf_to_jpg')]

    def test_zenity_reads_format_column(self):
        # Zenity defaults to printing the first text column (the radio state).
        def run(command, **kwargs):
            result = 'JPG\n' if '--print-column=2' in command else 'TRUE\n'
            return subprocess.CompletedProcess(command, 0, result)
        with patch.dict(os.environ, {'DISPLAY': ':test'}), \
                patch('core.ui_dialog.shutil.which', return_value='/usr/bin/zenity'), \
                patch('core.ui_dialog.subprocess.run', side_effect=run):
            self.assertEqual(show_fallback_zenity_dialog(
                {'desc': 'PDF'}, self.options, 'test.pdf'), self.options[1])

    def test_missing_dialog_does_not_silently_choose_png(self):
        with patch('core.ui_dialog.shutil.which', return_value=None):
            self.assertIsNone(show_fallback_zenity_dialog(
                {'desc': 'PDF'}, self.options, 'test.pdf'))


if __name__ == '__main__':
    unittest.main()
