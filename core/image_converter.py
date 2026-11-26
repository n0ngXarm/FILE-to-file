import base64
import io
import os
import sys
import shutil
import tempfile
import xml.etree.ElementTree as ET
from contextlib import contextmanager
from pathlib import Path
from PIL import Image, ImageOps, UnidentifiedImageError, features
from core.notify import send_notification, show_error_dialog
from core.utils import get_unique_output_path, require_output, run_conversion


def _ensure_rgb(img: Image.Image) -> Image.Image:
    """Flatten transparent images onto white for formats without alpha."""
    if img.mode in ("RGBA", "LA", "P"):
        rgba = img.convert("RGBA")
        background = Image.new("RGB", img.size, "white")
        background.paste(rgba, mask=rgba.getchannel("A"))
        rgba.close()
        return background
    return img if img.mode == "RGB" else img.convert("RGB")


def _source_kind(src: Path):
    with src.open('rb') as stream:
        header = stream.read(4096)
    text_header = header.decode('utf-16' if header[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig', errors='replace').lstrip()
    if (text_header.startswith('<') and '<svg' in text_header) or src.suffix.lower() == '.svg':
        return 'svg'
    if src.suffix.lower() in ('.heic', '.heif') or (
            header[4:8] == b'ftyp' and header[8:12] in
            (b'heic', b'heix', b'hevc', b'hevx', b'mif1', b'msf1')):
        return 'heic'
    return None


def _heic_to_png(src, output):
    errors = []
    binary = shutil.which('magick') or shutil.which('convert')
    if binary:
        try:
            run_conversion([binary, str(src), 'PNG:'+str(output)], output)
            return
        except RuntimeError as error:
            errors.append(str(error))
    if shutil.which('ffmpeg'):
        try:
            run_conversion(['ffmpeg', '-y', '-i', str(src), '-frames:v', '1',
                            str(output)], output)
            return
        except RuntimeError as error:
            errors.append(str(error))
    raise RuntimeError('ไม่สามารถอ่าน HEIC ได้ ต้องใช้ pillow-heif หรือ decoder ที่รองรับ HEIC'
                       + ('\n'+'\n'.join(errors) if errors else ''))


@contextmanager
def open_image(input_path):
    """Decode supported images once, respecting orientation and temporary files."""
    src = Path(input_path).resolve()
    with tempfile.TemporaryDirectory(prefix='file-to-file-image-') as temp:
        try:
            image = Image.open(src)
        except UnidentifiedImageError:
            kind = _source_kind(src)
            decoded = Path(temp) / 'decoded.png'
            if kind == 'svg':
                svg_to_png(str(src), str(decoded))
            elif kind == 'heic':
                try:
                    import pillow_heif
                    pillow_heif.register_heif_opener()
                except ImportError:
                    _heic_to_png(src, decoded)
                else:
                    try:
                        image = Image.open(src)
                    except (OSError, ValueError):
                        _heic_to_png(src, decoded)
                    else:
                        with image:
                            oriented = ImageOps.exif_transpose(image)
                            try:
                                yield oriented
                            finally:
                                oriented.close()
                        return
            else:
                raise
            image = Image.open(decoded)
        with image:
            oriented = ImageOps.exif_transpose(image)
            try:
                yield oriented
            finally:
                oriented.close()


def _save_image(image, output_path, target_ext):
    converted = image
    dpi = image.info.get('dpi')
    metadata = {'dpi': dpi} if isinstance(dpi, tuple) and len(dpi) == 2 else {}
    try:
        if target_ext in ('jpg', 'jpeg', 'jfif'):
            converted = _ensure_rgb(image)
            converted.save(output_path, 'JPEG', quality=95, subsampling=0,
                           optimize=True, **metadata)
        elif target_ext == 'png':
            if image.mode == 'CMYK':
                converted = image.convert('RGB')
            converted.save(output_path, 'PNG', optimize=True, **metadata)
        elif target_ext == 'webp':
            image.save(output_path, 'WEBP', quality=90)
        elif target_ext == 'ico':
            if image.width < 16 or image.height < 16:
                raise ValueError('ICO ต้องใช้ภาพขนาดอย่างน้อย 16 × 16 พิกเซล')
            converted = image.convert('RGBA')
            converted.save(output_path, 'ICO', sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])
        elif target_ext == 'bmp':
            converted = _ensure_rgb(image)
            converted.save(output_path, 'BMP')
        elif target_ext in ('tif', 'tiff'):
            if image.mode == 'P' and 'transparency' in image.info:
                converted = image.convert('RGBA')
            converted.save(output_path, 'TIFF', compression='tiff_deflate', **metadata)
        elif target_ext == 'tga':
            if image.mode not in ('RGB', 'RGBA', 'L', 'P') or (image.mode == 'P' and 'transparency' in image.info):
                converted = image.convert('RGBA')
            converted.save(output_path, 'TGA')
        elif target_ext in ('jp2', 'j2k', 'jpeg2000'):
            if not features.check('jpg_2000'):
                raise RuntimeError('Pillow ที่ใช้อยู่ไม่รองรับ JPEG2000')
            if image.mode not in ('RGB', 'RGBA', 'L', 'I;16'):
                converted = image.convert('RGBA')
            converted.save(output_path, 'JPEG2000', irreversible=False)
        else:
            image.save(output_path, target_ext.upper())
    finally:
        if converted is not image:
            converted.close()


def convert_image(input_path: str, target_format: str) -> str:
    target_ext = target_format.lower().lstrip('.')
    src = Path(input_path).resolve()
    output_path = src.with_suffix('.'+target_ext)
    if output_path == src:
        output_path = src.with_name(f'{src.stem}_converted.{target_ext}')
    output_path = get_unique_output_path(output_path)
    if target_ext == 'svg':
        try:
            root = ET.parse(src).getroot()
            is_svg = root.tag in ('svg', '{http://www.w3.org/2000/svg}svg')
        except ET.ParseError:
            is_svg = False
        if is_svg:
            shutil.copy2(src, output_path)
            return str(output_path)
        return png_to_svg(input_path)
    try:
        with open_image(src) as image:
            _save_image(image, output_path, target_ext)
        return require_output(output_path)
    except Exception:
        output_path.unlink(missing_ok=True)
        raise


def jfif_to_png(input_path: str) -> str:
    return convert_image(input_path, 'png')


def heic_to_format(input_path: str, target_format: str = 'jpg') -> str:
    return convert_image(input_path, target_format)


def png_to_svg(input_path: str) -> str:
    src = Path(input_path).resolve()
    output_path = get_unique_output_path(src.with_suffix('.svg'))
    with open_image(src) as image:
        # Potrace traces one-bit line art; applying it to colour photos loses detail.
        if image.mode == '1' and shutil.which('potrace'):
            with tempfile.TemporaryDirectory(prefix='file-to-file-trace-') as temp:
                pnm_path = Path(temp) / 'trace.pnm'
                image.save(pnm_path)
                try:
                    run_conversion(['potrace', str(pnm_path), '-s', '-o', str(output_path)], output_path)
                    return str(output_path)
                except RuntimeError:
                    pass
        width, height = image.size
        stream = io.BytesIO()
        _save_image(image, stream, 'png')
        data = base64.b64encode(stream.getvalue()).decode('ascii')
    content = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <image width="{width}" height="{height}" xlink:href="data:image/png;base64,{data}"/>
</svg>'''
    output_path.write_text(content, encoding='utf-8')
    return str(output_path)


def svg_to_png(input_path: str, output_path: str = None) -> str:
    src = Path(input_path).resolve()
    output = get_unique_output_path(Path(output_path) if output_path else src.with_suffix('.png'))
    errors = []
    binary = shutil.which('magick') or shutil.which('convert')
    if binary:
        try:
            run_conversion([binary, '-background', 'none', '-density', '300',
                            str(src), 'PNG:'+str(output)], output)
            return str(output)
        except RuntimeError as error:
            errors.append(str(error))
    try:
        import cairosvg
    except ImportError:
        pass
    else:
        try:
            cairosvg.svg2png(url=str(src), write_to=str(output), dpi=300)
            return require_output(output)
        except Exception as error:
            output.unlink(missing_ok=True)
            errors.append(str(error))
    raise RuntimeError('ไม่สามารถอ่าน SVG ได้ ต้องใช้ ImageMagick หรือ cairosvg'
                       + ('\n'+'\n'.join(errors) if errors else ''))


def main():
    if len(sys.argv) < 3:
        print('Usage: python3 -m core.image_converter <action> <file1> [file2...]')
        sys.exit(1)
    action, files = sys.argv[1], sys.argv[2:]
    formats = {'to_png':'png', 'webp_to_png':'png', 'jfif_to_png':'png',
               'to_jpg':'jpg', 'webp_to_jpg':'jpg', 'to_webp':'webp',
               'to_ico':'ico', 'to_svg':'svg', 'svg_to_png':'png',
               'heic_to_jpg':'jpg', 'heic_to_png':'png', 'to_bmp':'bmp',
               'to_tiff':'tiff', 'to_tif':'tif', 'to_tga':'tga', 'to_jp2':'jp2',
               'to_jpeg2000':'jp2'}
    if action not in formats:
        show_error_dialog('FILE-to-file', f'ไม่รู้จักคำสั่งแปลงภาพ: {action}')
        sys.exit(1)
    send_notification('FILE-to-file: Image', f'กำลังแปลง {len(files)} รูปภาพ...')
    success_count, errors = 0, []
    for filename in files:
        try:
            if not Path(filename).is_file():
                raise ValueError('ไม่พบไฟล์รูปภาพ')
            convert_image(filename, formats[action])
            success_count += 1
        except Exception as error:
            errors.append(f'{os.path.basename(filename)}: {error}')
    if errors:
        show_error_dialog('ข้อผิดพลาดในการแปลงรูปภาพ', '\n'.join(errors))
        sys.exit(1)
    send_notification('FILE-to-file: Image', f'แปลงภาพสำเร็จ {success_count} ไฟล์เรียบร้อยแล้ว')


if __name__ == '__main__':
    main()
