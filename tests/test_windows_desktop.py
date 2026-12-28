import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from core.auto_convert import detect_file_type, execute_conversion, get_ready_options_for_files


class CrossPlatformDesktopTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="filetofile-desktop-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_detect_file_type_magic_fallback_without_file_binary(self):
        png_path = self.root / "renamed_image.dat"
        Image.new("RGB", (32, 32), (10, 120, 110)).save(png_path, format="PNG")
        with patch("core.auto_convert.shutil.which", return_value=None):
            info = detect_file_type(str(png_path))
        self.assertEqual(info["category"], "image")
        self.assertEqual(info["mime"], "image/png")

    def test_execute_conversion_in_process_image_and_pdf(self):
        src = self.root / "ทดสอบ ภาพ.png"
        Image.new("RGBA", (40, 30), (20, 100, 200, 200)).save(src)

        outputs, errors = execute_conversion("core.image_converter", "to_jpg", [str(src)])
        self.assertEqual(errors, [])
        self.assertEqual(len(outputs), 1)
        with Image.open(outputs[0]) as img:
            self.assertEqual(img.format, "JPEG")
            self.assertEqual(img.size, (40, 30))

        pdf_outputs, pdf_errors = execute_conversion("core.pdf_doc", "images_to_pdf", [str(src)])
        self.assertEqual(pdf_errors, [])
        self.assertEqual(len(pdf_outputs), 1)
        self.assertTrue(Path(pdf_outputs[0]).read_bytes().startswith(b"%PDF-"))

    def test_get_ready_options_for_files_without_file_binary(self):
        src = self.root / "sample.png"
        Image.new("RGB", (48, 48), (12, 34, 56)).save(src)
        with patch("core.auto_convert.shutil.which", return_value=None):
            infos, ready, _ = get_ready_options_for_files([str(src)])
        self.assertEqual(infos[0]["category"], "image")
        keys = {opt[0] for opt in ready}
        self.assertTrue({"jpg", "webp", "pdf", "bmp", "tiff"}.issubset(keys))


if __name__ == "__main__":
    unittest.main()
