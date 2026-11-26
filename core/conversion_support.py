"""Check the selected inputs and installed backends before offering conversions."""
import importlib
import io
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from PIL import Image

from core.image_converter import _save_image, open_image


class ConversionSupport:
    def __init__(self, files, infos):
        self.files = files
        self.infos = infos
        self._modules = {}
        self._lists = {}
        self._images = {}
        self._streams = {}
        self._image_encoders = {}
        self._documents = {}

    def document_reason(self, filename, info):
        if filename not in self._documents:
            reason = None
            if info['category'] == 'pdf':
                binary = shutil.which('pdfinfo')
                if binary:
                    try:
                        subprocess.run([binary, filename], check=True, stdout=subprocess.DEVNULL,
                                       stderr=subprocess.PIPE, timeout=10)
                    except (OSError, subprocess.SubprocessError):
                        reason = 'อ่าน PDF นี้ไม่ได้ หรือ PDF ต้องใช้รหัสผ่าน'
            elif info['category'] == 'office' and Path(filename).suffix.lower() == '.csv':
                try:
                    from core.pdf_doc import _csv_input_filter
                    _csv_input_filter(Path(filename))
                except (OSError, ValueError) as error:
                    reason = str(error)
            self._documents[filename] = reason
        return self._documents[filename]

    def module_ready(self, name):
        if name not in self._modules:
            try:
                importlib.import_module(name)
            except Exception:
                self._modules[name] = False
            else:
                self._modules[name] = True
        return self._modules[name]

    def image_metadata(self, filename):
        if filename not in self._images:
            try:
                try:
                    source = Image.open(filename)
                except Exception:
                    # SVG/HEIC need an actual available decoder. Decode only to
                    # temporary storage; do not create any user output here.
                    with open_image(filename) as decoded:
                        result = self._image_details(decoded, oriented=True)
                else:
                    with source:
                        result = self._image_details(source)
                self._images[filename] = result
            except Exception:
                self._images[filename] = None
        return self._images[filename]

    @staticmethod
    def _image_details(image, oriented=False):
        width, height = image.size
        if not oriented and ('exif' in image.info or image.format == 'TIFF'):
            if image.getexif().get(274) in (5, 6, 7, 8):
                width, height = height, width
        return {'mode': image.mode, 'size': (width, height),
                'dpi': image.info.get('dpi'),
                'animated': bool(getattr(image, 'is_animated', False)),
                'multiple_frames': getattr(image, 'n_frames', 1) > 1}

    def image_target_ready(self, filename, target):
        metadata = self.image_metadata(filename)
        if metadata is None:
            return 'อ่านภาพนี้ด้วยตัวแปลงที่มีอยู่ไม่ได้'
        width, height = metadata['size']
        key = (metadata['mode'], min(width, 32), min(height, 32),
               repr(metadata['dpi']), target)
        if key not in self._image_encoders:
            try:
                with Image.new(metadata['mode'], (min(width, 32), min(height, 32))) as sample:
                    if metadata['dpi'] is not None:
                        sample.info['dpi'] = metadata['dpi']
                    output = io.BytesIO()
                    _save_image(sample, output, target)
                    output.seek(0)
                    with Image.open(output) as encoded:
                        encoded.load()
                self._image_encoders[key] = True
            except Exception:
                self._image_encoders[key] = False
        if not self._image_encoders[key]:
            return 'ขนาดหรือรูปแบบสีของภาพไม่รองรับปลายทางนี้ หรือตัวเข้ารหัสไม่พร้อม'
        return None

    def ffmpeg_names(self, flag):
        if flag not in self._lists:
            names = set()
            binary = shutil.which('ffmpeg')
            if binary:
                try:
                    result = subprocess.run([binary, '-hide_banner', flag], check=True,
                                            capture_output=True, text=True, timeout=5)
                    for line in result.stdout.splitlines():
                        parts = line.split()
                        if len(parts) < 2:
                            continue
                        flags = parts[0]
                        if flag in ('-encoders', '-decoders') and len(flags) == 6 and flags[0] in 'VAS':
                            names.add(parts[1])
                            if flag == '-decoders':
                                alias = re.search(r'\(codec ([^)]+)\)', line)
                                if alias:
                                    names.add(alias.group(1))
                        elif flag == '-muxers' and flags in ('E', 'DE'):
                            names.update(parts[1].split(','))
                        elif flag == '-filters' and set(flags) <= set('TSC.') and len(parts) > 2 and '->' in parts[2]:
                            names.add(parts[1])
                except (OSError, subprocess.SubprocessError):
                    pass
            self._lists[flag] = names
        return self._lists[flag]

    def streams(self, filename):
        if filename not in self._streams:
            try:
                binary = shutil.which('ffprobe')
                if not binary:
                    raise RuntimeError('missing ffprobe')
                result = subprocess.run([binary, '-v', 'error', '-show_streams', '-of', 'json', filename],
                                        capture_output=True, text=True, check=True, timeout=10)
                streams = json.loads(result.stdout)['streams']
                self._streams[filename] = {
                    'video': [s for s in streams if s.get('codec_type') == 'video'
                              and not s.get('disposition', {}).get('attached_pic')],
                    'audio': [s for s in streams if s.get('codec_type') == 'audio']}
            except (OSError, subprocess.SubprocessError, ValueError, KeyError, RuntimeError):
                self._streams[filename] = None
        return self._streams[filename]

    def media_reason(self, filename, action):
        if not shutil.which('ffmpeg'):
            return 'ยังไม่มีตัวแปลงเสียงและวิดีโอพร้อมใช้งาน'
        streams = self.streams(filename)
        if streams is None:
            return 'ตรวจข้อมูลเสียงและวิดีโอของไฟล์นี้ไม่ได้'
        audio_targets = {'to_mp3': ('libmp3lame', 'mp3'), 'to_wav': ('pcm_s16le', 'wav'),
                         'to_ogg': ('libvorbis', 'ogg'), 'to_flac': ('flac', 'flac'),
                         'to_opus': ('libopus', 'opus'), 'to_m4a': ('aac', 'ipod'),
                         'to_aac': ('aac', 'adts')}
        required_filters = set()
        if action in audio_targets:
            needed_streams = streams['audio']
            if not needed_streams:
                return 'ไฟล์นี้ไม่มีแทร็กเสียงให้แปลง'
            encoder, muxer = audio_targets[action]
            encoders = {encoder}
        else:
            needed_streams = streams['video']
            if not needed_streams:
                return 'ไฟล์นี้ไม่มีแทร็กวิดีโอให้แปลง'
            if action in ('video_to_gif', 'apng_to_gif'):
                encoders, muxer = {'gif'}, 'gif'
                required_filters = {'fps', 'scale', 'split', 'palettegen', 'paletteuse'}
            elif action == 'gif_to_apng':
                encoders, muxer = {'apng'}, 'apng'
            else:
                video_targets = {'to_mp4': 'mp4', 'to_mkv': 'matroska', 'to_mov': 'mov',
                                 'to_avi': 'avi', 'gif_to_mp4': 'mp4'}
                if action not in video_targets:
                    return 'รูปแบบนี้ยังไม่มีตัวแปลงพร้อมใช้งาน'
                muxer = video_targets[action]
                encoders = {'mpeg4'} if action == 'to_avi' else {'libx264'}
                if action == 'gif_to_mp4' or action in ('to_mkv', 'to_mov', 'to_avi'):
                    required_filters = {'pad'}
                if action != 'gif_to_mp4' and streams['audio']:
                    encoders.add('libmp3lame' if action == 'to_avi' else 'aac')
                    needed_streams = needed_streams + streams['audio']
        if not encoders <= self.ffmpeg_names('-encoders') or muxer not in self.ffmpeg_names('-muxers'):
            return 'ตัวเข้ารหัสสำหรับฟอร์แมตนี้ยังไม่พร้อมใช้งาน'
        if not required_filters <= self.ffmpeg_names('-filters'):
            return 'เครื่องมือปรับภาพสำหรับฟอร์แมตนี้ยังไม่พร้อมใช้งาน'
        decoders = self.ffmpeg_names('-decoders')
        if any(stream.get('codec_name') not in decoders for stream in needed_streams):
            return 'ตัวถอดรหัสของไฟล์ต้นทางนี้ยังไม่พร้อมใช้งาน'
        return None

    def reason(self, option, filename, info):
        key, title, module, action = option
        if info['category'] == 'image' and self.image_metadata(filename) is None:
            return 'อ่านภาพนี้ด้วยตัวแปลงที่มีอยู่ไม่ได้'
        if module == 'core.image_converter':
            return self.image_target_ready(filename, key)
        if module == 'core.pdf_doc':
            document_error = self.document_reason(filename, info)
            if document_error:
                return document_error
            if action == 'images_to_pdf':
                Image.init()
                return None if 'PDF' in Image.SAVE and not self.image_target_ready(filename, 'jpg') else 'ตัวแปลงภาพเป็น PDF ยังไม่พร้อมใช้งาน'
            if action == 'pdf_to_docx':
                return None if self.module_ready('pdf2docx') else 'ยังไม่มีตัวแปลง PDF เป็น Word พร้อมใช้งาน'
            if action in ('pdf_to_png', 'pdf_to_jpg'):
                return None if self.module_ready('pymupdf') or shutil.which('pdftoppm') else 'ยังไม่มีตัวแปลง PDF เป็นรูปภาพพร้อมใช้งาน'
            if action == 'pdf_to_epub':
                return None if shutil.which('ebook-convert') else 'ยังไม่มีตัวแปลงหนังสือ EPUB พร้อมใช้งาน'
            if action == 'epub_to_pdf':
                return None if shutil.which('ebook-convert') or (shutil.which('pandoc') and shutil.which('pdflatex')) else 'ยังไม่มีตัวแปลง EPUB เป็น PDF พร้อมใช้งาน'
            if not (shutil.which('libreoffice') or shutil.which('soffice')):
                return 'ยังไม่มี LibreOffice สำหรับแปลงเอกสาร'
            if action == 'office_to_csv':
                try:
                    from core.pdf_doc import spreadsheet_sheet_names
                    names = spreadsheet_sheet_names(filename)
                except ValueError as error:
                    return str(error)
                if len(names) > 1 and not (shutil.which('zenity') and
                        (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY'))):
                    return 'สมุดงานหลายชีตต้องใช้หน้าต่างเลือกชีตก่อนส่งออก CSV'
            return None
        if module == 'core.gif_converter' and action == 'images_to_gif':
            images = [self.image_metadata(path) for path in self.files]
            if any(image is None for image in images):
                return 'อ่านภาพบางไฟล์ไม่ได้'
            if any(image['multiple_frames'] for image in images):
                return 'การรวมภาพนิ่งไม่รองรับต้นฉบับที่มีหลายภาพในไฟล์เดียว'
            if len({image['size'] for image in images}) != 1:
                return 'ภาพที่จะรวมเป็น GIF ต้องมีขนาดเท่ากัน'
            return self.image_target_ready(filename, 'gif')
        if module in ('core.video_audio', 'core.gif_converter'):
            if action == 'gif_to_apng' and info['category'] == 'image' and not self.image_metadata(filename)['multiple_frames']:
                return 'ต้นฉบับมีภาพเดียว จึงไม่สามารถส่งออกเป็นภาพเคลื่อนไหวได้'
            return self.media_reason(filename, action)
        return 'รูปแบบนี้ยังไม่มีตัวแปลงพร้อมใช้งาน'


def filter_conversion_options(files, infos, options):
    support = ConversionSupport(files, infos)
    available, unavailable = [], []
    for option in options:
        reason = next((reason for filename, info in zip(files, infos)
                       if (reason := support.reason(option, filename, info))), None)
        if reason:
            unavailable.append({'format': option[0].upper(), 'reason': reason})
        else:
            if (option[2] == 'core.image_converter' or option[3] == 'images_to_pdf') and any(
                    info['category'] == 'image' and support.image_metadata(filename)['multiple_frames']
                    for filename, info in zip(files, infos)):
                option = (option[0], 'เฉพาะภาพแรก • '+option[1], option[2], option[3])
            available.append(option)
    return available, unavailable
