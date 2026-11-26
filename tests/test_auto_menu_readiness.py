import os
import subprocess
import sys
import tempfile
import shutil
import zipfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from core import auto_convert


class AutoMenuReadinessTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='filetofile-menu-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)

    def options(self,files):
        captured=[]
        def choose(info,options,name):
            captured.extend(options)
            return None
        with patch.object(auto_convert,'select_target_format',side_effect=choose), \
                patch.object(auto_convert,'show_error_dialog'), patch.object(auto_convert,'send_notification'):
            auto_convert.auto_convert_files([str(p) for p in files])
        return captured

    def test_pdf_hides_missing_word_and_epub_backends(self):
        source=self.root/'test.pdf'
        Image.new('RGB',(40,20)).save(source,'PDF')
        def which(name):
            return '/usr/bin/'+name if name in ('file','pdftoppm','pdfinfo') else None
        with patch.dict(sys.modules,{'pdf2docx':None,'pymupdf':None}),patch('shutil.which',side_effect=which):
            keys={o[0] for o in self.options([source])}
        self.assertEqual(keys,{'png','jpg'})

    def test_silent_video_does_not_offer_audio_extraction(self):
        source=self.root/'silent.mp4'
        subprocess.run(['ffmpeg','-y','-f','lavfi','-i','testsrc=duration=0.3:size=40x20:rate=10','-c:v','libx264',str(source)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        keys={o[0] for o in self.options([source])}
        self.assertNotIn('mp3',keys)
        self.assertNotIn('wav',keys)
        self.assertIn('mp4',keys)

    def test_tiny_image_does_not_offer_invalid_ico(self):
        source=self.root/'tiny.png'
        Image.new('RGB',(8,8)).save(source)
        keys={o[0] for o in self.options([source])}
        self.assertNotIn('ico',keys)
        self.assertIn('png',keys)

    def test_direct_tiny_ico_conversion_rejects_empty_icon(self):
        from core.image_converter import convert_image
        source=self.root/'tiny.png'
        Image.new('RGB',(8,8)).save(source)
        with self.assertRaisesRegex(ValueError,'16'):
            convert_image(str(source),'ico')
        self.assertFalse(source.with_suffix('.ico').exists())

    def test_video_with_audio_keeps_every_working_target(self):
        source=self.root/'with-audio.mp4'
        subprocess.run(['ffmpeg','-y','-f','lavfi','-i','testsrc=duration=0.3:size=40x20:rate=10',
                        '-f','lavfi','-i','sine=frequency=440:duration=0.3',
                        '-c:v','libx264','-c:a','aac',str(source)],check=True,
                        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
        self.assertEqual({o[0] for o in self.options([source])},
                         {'mp3','wav','gif','mp4','mkv','mov','avi'})

    def test_missing_jpeg2000_encoder_only_hides_jpeg2000(self):
        source=self.root/'photo.png'
        Image.new('RGB',(64,64)).save(source)
        with patch('core.image_converter.features.check',return_value=False):
            keys={o[0] for o in self.options([source])}
        self.assertNotIn('jp2',keys)
        self.assertEqual(keys,{'png','jpg','webp','pdf','ico','tiff','bmp','tga'})

    def test_mismatched_images_do_not_offer_animated_gif(self):
        sources=[]
        for index,size in enumerate(((40,20),(20,40))):
            source=self.root/f'image{index}.png'
            Image.new('RGB',size).save(source)
            sources.append(source)
        keys={o[0] for o in self.options(sources)}
        self.assertNotIn('gif',keys)
        self.assertIn('pdf',keys)

    def test_missing_office_tool_does_not_offer_document_exports(self):
        source=self.root/'notes.txt'
        source.write_text('plain text')
        with patch('shutil.which',return_value=None):
            self.assertEqual(self.options([source]),[])

    def test_multisheet_csv_is_hidden_without_a_sheet_picker(self):
        from tests.format_fixtures import make_workbook
        source=self.root/'sheets.xlsx'
        make_workbook(source)
        original=shutil.which
        with patch('shutil.which',side_effect=lambda name: None if name=='zenity' else original(name)):
            keys={o[0] for o in self.options([source])}
        self.assertEqual(keys,{'pdf','xlsx','ods'})

    def test_single_sheet_csv_does_not_require_a_picker(self):
        from tests.format_fixtures import make_workbook
        source=self.root/'one.xlsx'
        make_workbook(source,[('one','data')])
        original=shutil.which
        with patch('shutil.which',side_effect=lambda name: None if name=='zenity' else original(name)):
            keys={o[0] for o in self.options([source])}
        self.assertIn('csv',keys)

    def test_invalid_pdf_does_not_offer_conversion(self):
        source=self.root/'broken.pdf'
        source.write_bytes(b'%PDF-1.5\nnot a real PDF')
        self.assertEqual(self.options([source]),[])

    def test_image_with_csv_extension_still_offers_image_to_pdf(self):
        source=self.root/'wrong-extension.csv'
        Image.new('RGB',(64,32)).save(source,'PNG')
        self.assertIn('pdf',{o[0] for o in self.options([source])})

    def test_csv_that_is_not_utf8_does_not_offer_exports(self):
        source=self.root/'legacy.csv'
        source.write_bytes(b'name,value\n\xa1,1\n')
        self.assertEqual(self.options([source]),[])

    def test_animated_to_still_image_option_explains_first_frame(self):
        source=self.root/'animated.gif'
        frames=[Image.new('RGB',(40,20),color) for color in ('red','blue')]
        frames[0].save(source,save_all=True,append_images=frames[1:],duration=100,loop=0)
        for frame in frames:
            frame.close()
        png=next(option for option in self.options([source]) if option[0]=='png')
        self.assertIn('เฉพาะภาพแรก',png[1])

    def test_epub_without_backend_has_no_selectable_target(self):
        source=self.root/'book.epub'
        with zipfile.ZipFile(source,'w') as archive:
            archive.writestr('mimetype','application/epub+zip')
        with patch('shutil.which',return_value=None):
            self.assertEqual(self.options([source]),[])

    def test_pandoc_without_default_pdf_engine_is_not_offered(self):
        source=self.root/'book.epub'
        with zipfile.ZipFile(source,'w') as archive:
            archive.writestr('mimetype','application/epub+zip')
        with patch('shutil.which',side_effect=lambda name:'/usr/bin/pandoc' if name=='pandoc' else None):
            self.assertEqual(self.options([source]),[])

    def test_offered_tiff_and_tga_keep_paletted_png_transparency(self):
        from core.image_converter import convert_image
        source=self.root/'palette.png'
        original=Image.new('P',(32,16))
        original.putpalette([0,0,0,255,0,0]+[0]*762)
        original.putdata([0,1]*256)
        original.info['transparency']=0
        original.save(source)
        expected=original.convert('RGBA').tobytes()
        original.close()
        available={o[0] for o in self.options([source])}
        for fmt in ('tiff','tga'):
            with self.subTest(format=fmt):
                self.assertIn(fmt,available)
                output=convert_image(str(source),fmt)
                with Image.open(output) as image:
                    self.assertEqual(image.convert('RGBA').tobytes(),expected)

    def test_single_frame_gif_does_not_offer_fake_animated_png(self):
        source=self.root/'still.gif'
        Image.new('RGB',(64,32),'red').save(source)
        keys={o[0] for o in self.options([source])}
        self.assertNotIn('apng',keys)
        self.assertIn('png',keys)

    def test_direct_static_gif_to_apng_rejects_non_animated_output(self):
        from core.gif_converter import gif_to_apng
        source=self.root/'still.gif'
        Image.new('RGB',(64,32),'red').save(source)
        with self.assertRaisesRegex(ValueError,'เฟรม'):
            gif_to_apng(str(source))
        self.assertFalse(source.with_suffix('.png').exists())


if __name__=='__main__':
    unittest.main()
