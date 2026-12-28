import mimetypes
import os
import sys
import shutil
import subprocess
from pathlib import Path
from core.notify import send_notification, show_error_dialog
from core.ui_dialog import select_target_format
from core.utils import office_family
from core.conversion_support import filter_conversion_options


def _sniff_mime_bytes(src: Path) -> str:
    """Detect common binary MIME types directly from magic bytes (cross-platform fallback)."""
    try:
        with src.open("rb") as handle:
            head = handle.read(32)
    except OSError:
        return "application/octet-stream"
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"BM"):
        return "image/bmp"
    if head.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    if head.startswith(b"\x00\x00\x01\x00"):
        return "image/x-icon"
    if head.startswith(b"\x00\x00\x00\x0cjP  \r\n\x87\n"):
        return "image/jp2"
    if b"<svg" in head.lower():
        return "image/svg+xml"
    guessed, _ = mimetypes.guess_type(str(src))
    return guessed or "application/octet-stream"


def detect_file_type(file_path: str) -> dict:
    """
    Detects the true type of a file using both extension and system MIME analysis.
    """
    src = Path(file_path)
    ext = src.suffix.lower().lstrip(".")

    mime = "application/octet-stream"
    human_desc = "Unknown File"

    if shutil.which("file"):
        try:
            res = subprocess.run(["file", "--mime-type", "-b", "--", str(src)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True)
            mime = res.stdout.strip() or mime
        except Exception:
            pass
        try:
            res2 = subprocess.run(["file", "-b", "--", str(src)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, check=True)
            human_desc = res2.stdout.strip() or human_desc
        except Exception:
            pass

    if mime == "application/octet-stream":
        mime = _sniff_mime_bytes(src)

    # Trust recognized content before the filename extension.
    office_mimes = {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/msword", "application/vnd.ms-excel", "application/vnd.ms-powerpoint",
        "application/vnd.oasis.opendocument.text",
        "application/vnd.oasis.opendocument.spreadsheet",
        "application/vnd.oasis.opendocument.presentation",
        "text/plain", "text/markdown", "text/csv",
        "application/rtf", "text/rtf",
    }
    category = "unknown"
    if mime == "application/pdf":
        category = "pdf"
    elif mime.startswith("image/"):
        category = "image"
    elif mime.startswith("video/"):
        category = "video"
    elif mime.startswith("audio/"):
        category = "audio"
    elif "epub" in mime:
        category = "epub"
    elif mime in office_mimes:
        category = "office"
    else:
        extensions = {
            "pdf": {"pdf"},
            "image": {"png", "jpg", "jpeg", "webp", "gif", "heic", "heif", "jfif", "bmp", "tif", "tiff", "ico", "svg", "apng", "tga", "jp2", "j2k", "jpx"},
            "video": {"mp4", "mkv", "avi", "mov", "webm", "flv", "wmv", "m4v"},
            "audio": {"mp3", "wav", "ogg", "aac", "m4a", "flac", "wma", "opus"},
            "office": {"docx", "doc", "xlsx", "xls", "pptx", "ppt", "odt", "ods", "odp", "txt", "md", "csv", "rtf"},
            "epub": {"epub"},
        }
        for candidate, suffixes in extensions.items():
            if ext in suffixes:
                category = candidate
                break
    labels = {"pdf": "เอกสาร PDF", "image": "ไฟล์รูปภาพ", "video": "ไฟล์วิดีโอ",
              "audio": "ไฟล์เสียง", "office": "เอกสาร Office / ข้อความ", "epub": "หนังสือ EPUB"}
    if category in labels:
        human_desc = f"{labels[category]} ({mime} / .{ext})"

    animated = False
    if category == "image" and mime in ("image/png", "image/apng", "image/vnd.mozilla.apng", "image/gif"):
        try:
            from PIL import Image
            with Image.open(src) as image:
                animated = bool(getattr(image, "is_animated", False))
        except OSError:
            pass
    return {
        "animated": animated,
        "category": category,
        "mime": mime,
        "desc": human_desc,
        "ext": ext
    }

def get_options_for_category(category: str, is_multiple: bool = False) -> list:
    """
    Returns available conversion options: (key, title, module, action)
    """
    if category == "pdf":
        return [
            ("docx", "Word (.docx) - แปลงเป็นเอกสารแก้ไขข้อความได้", "core.pdf_doc", "pdf_to_docx"),
            ("png", "รูปภาพ PNG - 300 DPI แยกภาพทุกหน้า", "core.pdf_doc", "pdf_to_png"),
            ("jpg", "รูปภาพ JPG - 300 DPI แยกภาพทุกหน้า", "core.pdf_doc", "pdf_to_jpg"),
            ("epub", "Ebook (.epub) - แปลงเป็นหนังสือดิจิทัล", "core.pdf_doc", "pdf_to_epub"),
        ]
    elif category == "image":
        opts = [
            ("png", "PNG - รูปภาพคมชัดสูง / รองรับพื้นหลังโปร่งใส", "core.image_converter", "to_png"),
            ("jpg", "JPG - รูปภาพขนาดกะทัดรัดมาตรฐาน", "core.image_converter", "to_jpg"),
            ("webp", "WebP - รูปภาพโหลดเร็ว ประหยัดพื้นที่จัดเก็บ", "core.image_converter", "to_webp"),
            ("pdf", "PDF - รวมภาพเป็นเอกสาร PDF", "core.pdf_doc", "images_to_pdf"),
            ("ico", "ICO - ไอคอนหลายขนาด (16x16 ถึง 256x256)", "core.image_converter", "to_ico"),
            ("tiff", "TIFF - เก็บรายละเอียดภาพแบบไม่สูญเสีย", "core.image_converter", "to_tiff"),
            ("bmp", "BMP - ภาพมาตรฐานแบบไม่บีบอัด", "core.image_converter", "to_bmp"),
            ("tga", "TGA - ภาพสำหรับงานกราฟิก / รองรับความโปร่งใส", "core.image_converter", "to_tga"),
            ("jp2", "JPEG2000 (.jp2) - บีบอัดแบบไม่สูญเสียรายละเอียด", "core.image_converter", "to_jp2"),
        ]
        if is_multiple:
            opts.append(("gif", "GIF - รวมภาพทั้งหมดเป็นภาพเคลื่อนไหว", "core.gif_converter", "images_to_gif"))
        return opts
    elif category == "video":
        return [
            ("mp3", "MP3 - แยกดูดเสียงออกจากวิดีโอ (คุณภาพสูง)", "core.video_audio", "to_mp3"),
            ("gif", "GIF - แปลงคลิปเป็นภาพเคลื่อนไหว GIF", "core.gif_converter", "video_to_gif"),
            ("mp4", "MP4 - แปลงเป็นวิดีโอมาตรฐานสากล H.264", "core.video_audio", "to_mp4"),
            ("wav", "WAV - แยกเสียงแบบไม่สูญเสียคุณภาพ (Lossless)", "core.video_audio", "to_wav"),
            ("mkv", "MKV - วิดีโอ H.264 และเสียง AAC", "core.video_audio", "to_mkv"),
            ("mov", "MOV - วิดีโอ QuickTime H.264", "core.video_audio", "to_mov"),
            ("avi", "AVI - วิดีโอ MPEG-4 และเสียง MP3", "core.video_audio", "to_avi"),
        ]
    elif category == "audio":
        return [
            ("mp3", "MP3 - แปลงเป็นไฟล์เสียงมาตรฐานสากล", "core.video_audio", "to_mp3"),
            ("wav", "WAV - แปลงเป็นเสียง Lossless", "core.video_audio", "to_wav"),
            ("ogg", "OGG - แปลงเป็นเสียง Vorbis", "core.video_audio", "to_ogg"),
            ("flac", "FLAC - เสียงบีบอัดแบบไม่สูญเสีย", "core.video_audio", "to_flac"),
            ("opus", "OPUS - เสียงขนาดเล็ก คุณภาพดี", "core.video_audio", "to_opus"),
            ("m4a", "M4A - เสียง AAC ในไฟล์ M4A", "core.video_audio", "to_m4a"),
            ("aac", "AAC - ไฟล์เสียง AAC", "core.video_audio", "to_aac"),
        ]
    elif category == "epub":
        return [("pdf", "PDF - แปลงหนังสือ EPUB เป็น PDF", "core.pdf_doc", "epub_to_pdf")]
    elif category == "office":
        return [
            ("pdf", "PDF - บันทึกเป็นเอกสาร PDF มาตรฐาน", "core.pdf_doc", "doc_to_pdf"),
        ]
    return []


def ask_user_choice_zenity(file_info: dict, options: list, filename: str) -> tuple:
    from core.ui_dialog import show_fallback_zenity_dialog
    return show_fallback_zenity_dialog(file_info, options, filename)


def _options_for_file(info, is_multiple):
    options = get_options_for_category(info["category"], is_multiple)
    if info["category"] == "office":
        family = office_family(info.get("ext", ""), info.get("mime", ""))
        if family == "writer":
            options += [
                ("docx", "DOCX - เอกสาร Word", "core.pdf_doc", "office_to_docx"),
                ("odt", "ODT - เอกสาร OpenDocument", "core.pdf_doc", "office_to_odt"),
                ("rtf", "RTF - เอกสารข้อความพร้อมรูปแบบ", "core.pdf_doc", "office_to_rtf"),
                ("txt", "TXT UTF-8 - เฉพาะข้อความ ไม่เก็บรูปแบบเอกสาร", "core.pdf_doc", "office_to_txt"),
            ]
        elif family == "calc":
            options += [
                ("xlsx", "XLSX - สมุดงาน Excel", "core.pdf_doc", "office_to_xlsx"),
                ("ods", "ODS - สมุดงาน OpenDocument", "core.pdf_doc", "office_to_ods"),
                ("csv", "CSV UTF-8 - ส่งออกค่าข้อมูลจากชีตที่เลือก", "core.pdf_doc", "office_to_csv"),
            ]
    if info.get("mime") == "image/gif":
        options += [
            ("mp4", "MP4 - แปลง GIF เป็นวิดีโอ", "core.gif_converter", "gif_to_mp4"),
            ("apng", "APNG - ภาพเคลื่อนไหว PNG", "core.gif_converter", "gif_to_apng"),
        ]
    elif info.get("mime") in ("image/png", "image/apng", "image/vnd.mozilla.apng") and info.get("animated"):
        options = [option for option in options if option[0] != "gif"]
        options.append(("gif", "GIF - แปลง APNG เป็น GIF", "core.gif_converter", "apng_to_gif"))
    return options


def get_ready_options_for_files(files: list):
    """Return (infos, ready_options, unavailable_options) for a list of existing file paths."""
    infos = [detect_file_type(filename) for filename in files]
    is_multiple = len(files) > 1
    options = _options_for_file(infos[0], is_multiple)
    for info in infos[1:]:
        compatible = {(o[0], o[2], o[3]) for o in _options_for_file(info, is_multiple)}
        options = [o for o in options if (o[0], o[2], o[3]) in compatible]
    if not options:
        return infos, [], []
    ready, unavailable = filter_conversion_options(files, infos, options)
    return infos, ready, unavailable


def execute_conversion(module: str, action: str, files: list, sheet=None) -> tuple:
    """Execute a conversion action directly in-process (works in normal Python and frozen builds).

    Returns (outputs: list[str], errors: list[str]).
    """
    outputs = []
    errors = []

    if module == "core.image_converter":
        from core.image_converter import convert_image, png_to_svg
        formats = {
            "to_png": "png", "webp_to_png": "png", "jfif_to_png": "png",
            "to_jpg": "jpg", "webp_to_jpg": "jpg", "to_webp": "webp",
            "to_ico": "ico", "to_svg": "svg", "svg_to_png": "png",
            "heic_to_jpg": "jpg", "heic_to_png": "png", "to_bmp": "bmp",
            "to_tiff": "tiff", "to_tif": "tif", "to_tga": "tga",
            "to_jp2": "jp2", "to_jpeg2000": "jp2",
        }
        if action not in formats:
            return [], [f"ไม่รู้จักคำสั่งแปลงภาพ: {action}"]
        for filename in files:
            try:
                if not Path(filename).is_file():
                    raise ValueError("ไม่พบไฟล์รูปภาพ")
                out = png_to_svg(filename) if action == "to_svg" else convert_image(filename, formats[action])
                outputs.append(str(out))
            except Exception as error:
                errors.append(f"{os.path.basename(filename)}: {error}")
        return outputs, errors

    if module == "core.pdf_doc":
        from core.pdf_doc import (
            epub_to_pdf, images_to_pdf, office_to_format,
            office_to_pdf, pdf_to_docx, pdf_to_epub, pdf_to_images,
        )
        if action == "images_to_pdf":
            try:
                outputs.append(str(images_to_pdf(files)))
            except Exception as error:
                errors.append(str(error))
            return outputs, errors
        new_actions = {
            "office_to_docx": "docx", "office_to_odt": "odt",
            "office_to_rtf": "rtf", "office_to_txt": "txt",
            "office_to_xlsx": "xlsx", "office_to_ods": "ods",
            "office_to_csv": "csv",
        }
        for filename in files:
            try:
                if not Path(filename).is_file():
                    raise ValueError("ไม่พบไฟล์")
                if action in new_actions:
                    out = office_to_format(filename, new_actions[action], sheet=sheet)
                    if out is not None:
                        outputs.append(str(out))
                elif action in ("pdf_to_docx", "pdf_to_word"):
                    outputs.append(str(pdf_to_docx(filename)))
                elif action == "pdf_to_png":
                    outputs.extend(str(p) for p in pdf_to_images(filename, "png"))
                elif action == "pdf_to_jpg":
                    outputs.extend(str(p) for p in pdf_to_images(filename, "jpg"))
                elif action in ("doc_to_pdf", "office_to_pdf"):
                    out = epub_to_pdf(filename) if Path(filename).suffix.lower() == ".epub" else office_to_pdf(filename)
                    outputs.append(str(out))
                elif action == "epub_to_pdf":
                    outputs.append(str(epub_to_pdf(filename)))
                elif action == "pdf_to_epub":
                    outputs.append(str(pdf_to_epub(filename)))
                else:
                    raise ValueError(f"ไม่รู้จักคำสั่งแปลงเอกสาร: {action}")
            except Exception as error:
                errors.append(f"{os.path.basename(filename)}: {error}")
        return outputs, errors

    if module == "core.video_audio":
        from core.video_audio import audio_to_format, video_to_format, video_to_mp3, video_to_mp4
        for filename in files:
            try:
                if not Path(filename).is_file():
                    raise ValueError("ไม่พบไฟล์")
                if action in ("to_mp4", "mov_to_mp4"):
                    out = video_to_mp4(filename)
                elif action in ("to_mkv", "to_mov", "to_avi"):
                    out = video_to_format(filename, action[3:])
                elif action in ("to_mp3", "video_to_mp3", "audio_to_mp3"):
                    out = video_to_mp3(filename)
                elif action.startswith("to_"):
                    out = audio_to_format(filename, action[3:])
                else:
                    raise ValueError(f"ไม่รู้จักคำสั่งแปลงสื่อ: {action}")
                outputs.append(str(out))
            except Exception as error:
                errors.append(f"{os.path.basename(filename)}: {error}")
        return outputs, errors

    if module == "core.gif_converter":
        from core.gif_converter import apng_to_gif, gif_to_apng, gif_to_mp4, images_to_gif, video_to_gif
        if action == "images_to_gif":
            try:
                outputs.append(str(images_to_gif(files)))
            except Exception as error:
                errors.append(str(error))
            return outputs, errors
        for filename in files:
            try:
                if not Path(filename).is_file():
                    raise ValueError("ไม่พบไฟล์")
                if action in ("video_to_gif", "mp4_to_gif", "mov_to_gif", "webm_to_gif", "avi_to_gif"):
                    out = video_to_gif(filename)
                elif action == "gif_to_mp4":
                    out = gif_to_mp4(filename)
                elif action == "gif_to_apng":
                    out = gif_to_apng(filename)
                elif action == "apng_to_gif":
                    out = apng_to_gif(filename)
                else:
                    raise ValueError(f"ไม่รู้จักคำสั่งแปลง GIF: {action}")
                outputs.append(str(out))
            except Exception as error:
                errors.append(f"{os.path.basename(filename)}: {error}")
        return outputs, errors

    return [], [f"ไม่รู้จักโมดูลแปลงไฟล์: {module}"]


def auto_convert_files(files: list):
    if not files:
        show_error_dialog("FILE-to-file", "ไม่มีไฟล์ที่ถูกเลือก")
        return 1
    files = [str(Path(filename).absolute()) for filename in files]
    for filename in files:
        if not Path(filename).is_file():
            show_error_dialog("FILE-to-file", f"ไม่พบไฟล์: {filename}")
            return 1
    infos = [detect_file_type(filename) for filename in files]
    is_multiple = len(files) > 1
    options = _options_for_file(infos[0], is_multiple)
    for info in infos[1:]:
        compatible = {(o[0], o[2], o[3]) for o in _options_for_file(info, is_multiple)}
        options = [o for o in options if (o[0], o[2], o[3]) in compatible]
    if not options:
        show_error_dialog("FILE-to-file", "ไม่มีรูปแบบแปลงที่ใช้ร่วมกันได้สำหรับไฟล์ที่เลือก กรุณาเลือกไฟล์ประเภทเดียวกันที่รองรับ")
        return 1
    options, unavailable = filter_conversion_options(files, infos, options)
    if not options:
        reasons = list(dict.fromkeys(item['reason'] for item in unavailable))
        show_error_dialog("FILE-to-file", "ยังไม่มีรูปแบบที่พร้อมใช้สำหรับไฟล์ที่เลือก:\n" + "\n".join(reasons))
        return 1
    display_name = os.path.basename(files[0])
    if is_multiple:
        display_name += f" (และอีก {len(files) - 1} ไฟล์)"
    try:
        display_info = dict(infos[0], unavailable_formats=unavailable)
        choice = select_target_format(display_info, options, display_name)
    except RuntimeError as error:
        show_error_dialog("FILE-to-file", str(error))
        return 1
    if choice is None:
        return 0
    if choice not in options:
        show_error_dialog("FILE-to-file", "รูปแบบที่เลือกไม่รองรับไฟล์ชุดนี้")
        return 1
    key, title, module, action = choice
    send_notification("FILE-to-file", f"กำลังแปลงไฟล์เป็น {key.upper()}...")
    try:
        return subprocess.run([sys.executable, "-m", module, action] + files).returncode
    except OSError as error:
        show_error_dialog("FILE-to-file", str(error))
        return 1


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 -m core.auto_convert [action] <file1> [file2...]")
        sys.exit(1)

    args = sys.argv[1:]
    if args[0] == "auto":
        files = args[1:]
    else:
        files = args

    sys.exit(auto_convert_files(files))

if __name__ == "__main__":
    main()
