import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from core import auto_convert, image_converter, pdf_doc, ui_dialog, video_audio
from tests.format_fixtures import make_workbook


class FormatExtensionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='filetofile-new-formats-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.source=self.root/'ภาพ ต้นฉบับ.png'
        image=Image.new('RGB',(48,24))
        image.putdata([(x*5%256,y*10%256,(x+y)*7%256) for y in range(24) for x in range(48)])
        image.save(self.source)
        image.close()
        self.book=self.root/'หลายชีต.xlsx'
        make_workbook(self.book)

    def test_new_image_targets_have_correct_bytes_and_preserve_pixels(self):
        before=hashlib.sha256(self.source.read_bytes()).hexdigest()
        with Image.open(self.source) as original:
            pixels=original.tobytes()
        for target,fmt in [('tiff','TIFF'),('bmp','BMP'),('tga','TGA'),('jp2','JPEG2000')]:
            with self.subTest(target=target):
                output=image_converter.convert_image(str(self.source),target)
                with Image.open(output) as image:
                    self.assertEqual(image.format,fmt)
                    self.assertEqual(image.size,(48,24))
                    self.assertEqual(image.convert('RGB').tobytes(),pixels)
                second=image_converter.convert_image(str(self.source),target)
                self.assertNotEqual(output,second)
                self.assertTrue(Path(output).exists())
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),before)

    def test_new_image_actions_work_through_cli_dispatch(self):
        for action,ext in [('to_tiff','tiff'),('to_bmp','bmp'),('to_tga','tga'),('to_jp2','jp2')]:
            with self.subTest(action=action),patch.object(sys,'argv',['image',action,str(self.source)]), \
                    patch.object(image_converter,'send_notification'):
                image_converter.main()
                self.assertTrue(self.source.with_suffix('.'+ext).exists())

    def test_transparent_images_keep_alpha_in_supported_new_formats(self):
        source=self.root/'alpha.png'
        original=Image.new('RGBA',(24,12),(12,34,56,128))
        original.save(source)
        for fmt in ('tiff','tga','jp2'):
            with self.subTest(format=fmt):
                output=image_converter.convert_image(str(source),fmt)
                with Image.open(output) as image:
                    self.assertEqual(image.convert('RGBA').tobytes(),original.tobytes())
        original.close()

    def test_menu_contains_all_requested_media_formats(self):
        expected={'image':{'tiff','bmp','tga','jp2'},'audio':{'flac','opus','m4a','aac'},'video':{'mkv','mov','avi'}}
        for category,keys in expected.items():
            with self.subTest(category=category):
                options=auto_convert.get_options_for_category(category)
                self.assertTrue(keys <= {o[0] for o in options})
                self.assertEqual(len(options),len({o[0] for o in options}))

    def test_word_and_spreadsheet_menus_only_offer_compatible_targets(self):
        writer=auto_convert._options_for_file({'category':'office','ext':'docx','mime':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'},False)
        calc=auto_convert._options_for_file({'category':'office','ext':'xlsx','mime':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'},False)
        self.assertEqual({o[0] for o in writer},{'pdf','docx','odt','rtf','txt'})
        self.assertEqual({o[0] for o in calc},{'pdf','xlsx','ods','csv'})
        slides=auto_convert._options_for_file({'category':'office','ext':'pptx','mime':'application/vnd.openxmlformats-officedocument.presentationml.presentation'},False)
        self.assertEqual({o[0] for o in slides},{'pdf'})

    def test_comma_separated_text_file_keeps_writer_conversion_options(self):
        text=self.root/'notes.txt'
        text.write_text('Name,Value\nHello,1\nWorld,2\n')
        options=auto_convert._options_for_file(auto_convert.detect_file_type(str(text)),False)
        self.assertEqual({o[0] for o in options},{'pdf','docx','odt','rtf','txt'})

    def test_xlsx_sheet_names_are_not_silently_dropped(self):
        self.assertEqual(pdf_doc.spreadsheet_sheet_names(str(self.book)),['ชีตแรก','ชีตสอง'])

    def test_multisheet_csv_requires_a_selection_without_gui(self):
        with patch.dict(os.environ,{'DISPLAY':'','WAYLAND_DISPLAY':''}), \
                patch('core.pdf_doc.run_conversion') as run:
            with self.assertRaisesRegex(RuntimeError,'--sheet'):
                pdf_doc.office_to_format(str(self.book),'csv')
            run.assert_not_called()
        self.assertEqual(list(self.root.glob('*.csv')),[])

    def test_csv_cancel_does_not_convert_or_create_output(self):
        with patch('core.pdf_doc.select_spreadsheet_sheet',return_value=None), \
                patch('core.pdf_doc.run_conversion') as run:
            self.assertIsNone(pdf_doc.office_to_format(str(self.book),'csv'))
            run.assert_not_called()
        self.assertEqual(list(self.root.glob('*.csv')),[])

    def test_csv_sheet_outside_workbook_is_rejected(self):
        for sheet in (0,3,-1):
            with self.subTest(sheet=sheet),patch('core.pdf_doc.run_conversion') as run:
                with self.assertRaisesRegex(ValueError,'หมายเลขชีต'):
                    pdf_doc.office_to_format(str(self.book),'csv',sheet=sheet)
                run.assert_not_called()

    def test_sheet_picker_keeps_the_chosen_sheet_index(self):
        with patch.dict(os.environ,{'DISPLAY':':test'}), \
                patch('core.ui_dialog.shutil.which',return_value='/usr/bin/zenity'), \
                patch('core.ui_dialog.subprocess.run',return_value=subprocess.CompletedProcess([],0,'2\n','')):
            self.assertEqual(ui_dialog.select_spreadsheet_sheet(['หนึ่ง','สอง'],'file.xlsx'),2)

    def test_incompatible_office_conversion_never_starts_backend(self):
        with patch('core.pdf_doc.run_conversion') as run:
            with self.assertRaisesRegex(ValueError,'ไม่เข้ากัน'):
                pdf_doc.office_to_format(str(self.book),'docx')
            run.assert_not_called()

    def test_new_office_cli_passes_sheet_selection(self):
        with patch.object(sys,'argv',['pdf_doc','office_to_csv','--sheet','2',str(self.book)]), \
                patch('core.pdf_doc.office_to_format',return_value='result.csv') as convert, \
                patch('core.pdf_doc.send_notification'):
            pdf_doc.main()
        convert.assert_called_once_with(str(self.book),'csv',sheet=2)

    def test_new_audio_and_video_cli_actions_reach_matching_encoders(self):
        for fmt in ('flac','opus','m4a','aac','mkv','mov','avi'):
            with self.subTest(fmt=fmt),patch.object(sys,'argv',['media','to_'+fmt,str(self.source)]), \
                    patch('core.video_audio.send_notification'), \
                    patch('core.video_audio.audio_to_format',return_value='result.'+fmt) as audio, \
                    patch('core.video_audio.video_to_format',return_value='result.'+fmt) as video:
                video_audio.main()
                if fmt in ('mkv','mov','avi'):
                    video.assert_called_once_with(str(self.source),fmt)
                    audio.assert_not_called()
                else:
                    audio.assert_called_once_with(str(self.source),fmt)
                    video.assert_not_called()


if __name__=='__main__':
    unittest.main()
