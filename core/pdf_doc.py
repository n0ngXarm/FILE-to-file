import os
import sys
import shutil
import subprocess
import tempfile
import csv
import argparse
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image
from core.image_converter import open_image, _ensure_rgb
from core.notify import send_notification, show_error_dialog
from core.utils import get_unique_output_path, require_output, run_conversion
from core.utils import office_family
from core.ui_dialog import select_spreadsheet_sheet

def pdf_to_docx(input_path: str) -> str:
    """Converts PDF document to editable Word .docx format."""
    src = Path(input_path).resolve()
    output_path = get_unique_output_path(src.with_suffix(".docx"))

    try:
        from pdf2docx import Converter
    except ImportError as error:
        raise RuntimeError("PDF → Word ต้องใช้แพ็กเกจ pdf2docx ซึ่งยังไม่พร้อมใช้งาน") from error
    cv = Converter(str(src))
    try:
        cv.convert(str(output_path), start=0, end=None)
        return require_output(output_path)
    except Exception:
        output_path.unlink(missing_ok=True)
        raise
    finally:
        cv.close()

def pdf_to_images(input_path: str, fmt: str = "png", dpi: int = 300) -> list:
    """Renders each PDF page at 300 DPI by default, preserving existing files."""
    src = Path(input_path).resolve()
    fmt = fmt.lower().lstrip(".")
    if fmt not in ("png", "jpg", "jpeg"):
        raise ValueError("รองรับภาพจาก PDF เฉพาะ PNG และ JPG/JPEG")
    if dpi <= 0:
        raise ValueError("DPI ต้องมากกว่า 0")
    out_files = []

    try:
        import pymupdf as fitz
    except ImportError:
        fitz = None

    if fitz is not None:
        with fitz.open(str(src)) as doc:
            mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
            for page_num, page in enumerate(doc, start=1):
                pix = page.get_pixmap(matrix=mat, alpha=fmt == "png")
                out_file = get_unique_output_path(
                    src.parent / f"{src.stem}_page_{page_num}.{fmt}")
                with Image.frombytes("RGBA" if pix.alpha else "RGB",
                                     (pix.width, pix.height), pix.samples) as image:
                    if fmt == "png":
                        image.save(out_file, "PNG", dpi=(dpi, dpi))
                    else:
                        image.save(out_file, "JPEG", quality=95, subsampling=0,
                                   dpi=(dpi, dpi))
                out_files.append(str(out_file))
        return out_files

    # Fallback to pdftoppm
    if shutil.which("pdftoppm"):
        # Poppler calls JPEG "jpeg", even when the requested suffix is .jpg.
        flag = "-png" if fmt == "png" else "-jpeg"
        rendered_ext = "png" if fmt == "png" else "jpg"
        # Render separately so repeat conversions cannot overwrite earlier images
        # or return unrelated files from a broad glob of the source directory.
        with tempfile.TemporaryDirectory(prefix="file-to-file-pdf-") as temp_dir:
            prefix = str(Path(temp_dir) / "page")
            cmd = ["pdftoppm", flag, "-r", str(dpi)]
            if fmt != "png":
                cmd.extend(["-jpegopt", "quality=95"])
            cmd.extend([str(src), prefix])
            run_conversion(cmd)
            pages = sorted(Path(temp_dir).glob(f"page-*.{rendered_ext}"),
                           key=lambda p: int(p.stem.rsplit("-", 1)[1]))
            if not pages:
                raise RuntimeError("ไม่พบภาพผลลัพธ์จากการแปลง PDF")
            for page in pages:
                page_num = int(page.stem.rsplit("-", 1)[1])
                out_file = get_unique_output_path(
                    src.parent / f"{src.stem}_page_{page_num}.{fmt}")
                shutil.move(str(page), str(out_file))
                out_files.append(str(out_file))
        return out_files

    raise RuntimeError("ไม่สามารถแปลง PDF เป็นภาพได้ กรุณาติดตั้ง pymupdf หรือ poppler-utils")

def images_to_pdf(image_paths: list, output_path: str = None) -> str:
    """Combines multiple image files into a single multi-page PDF document."""
    if not image_paths:
        raise ValueError("ไม่มีไฟล์รูปภาพให้รวม")

    first_path = Path(image_paths[0]).resolve()
    if not output_path:
        if len(image_paths) == 1:
            target = first_path.with_suffix(".pdf")
        else:
            target = first_path.parent / f"Combined_{first_path.stem}.pdf"
        output_path = str(get_unique_output_path(target))
    else:
        output_path = str(get_unique_output_path(Path(output_path)))

    images = []
    try:
        for filename in image_paths:
            with open_image(filename) as image:
                rgb = _ensure_rgb(image)
                try:
                    images.append(rgb.copy())
                finally:
                    if rgb is not image:
                        rgb.close()
        images[0].save(output_path, "PDF", resolution=100.0, quality=95,
                       subsampling=0, save_all=True, append_images=images[1:])
        return require_output(output_path)
    except Exception:
        Path(output_path).unlink(missing_ok=True)
        raise
    finally:
        for image in images:
            image.close()

def office_to_pdf(input_path: str) -> str:
    """Converts DOCX, PPTX, XLSX, ODT, TXT to PDF using LibreOffice headless."""
    return _convert_office(input_path, "pdf", "pdf")


def _csv_input_filter(src):
    try:
        with src.open(encoding="utf-8-sig", newline="") as stream:
            columns = max((len(row) for row in csv.reader(stream, strict=True)), default=0)
    except (UnicodeError, csv.Error) as error:
        raise ValueError("CSV ต้องเป็น UTF-8 และคั่นคอลัมน์ด้วย comma อย่างถูกต้อง") from error
    if columns == 0:
        raise ValueError("CSV ไม่มีข้อมูลให้แปลง")
    # Preserve untyped CSV strings, including leading zeroes and literal formulas.
    formats = "/".join(f"{index}/2" for index in range(1, columns + 1))
    return f"Text - txt - csv (StarCalc):44,34,76,1,{formats},0,true,false,false,false,false,0,false,false,false"


def spreadsheet_sheet_names(input_path: str) -> list:
    src = Path(input_path)
    if src.suffix.lower() == ".csv":
        return ["ข้อมูล"]
    try:
        with zipfile.ZipFile(src) as archive:
            if "xl/workbook.xml" in archive.namelist():
                root = ET.fromstring(archive.read("xl/workbook.xml"))
                names = [sheet.attrib["name"] for sheet in root.findall("{*}sheets/{*}sheet")]
            else:
                root = ET.fromstring(archive.read("content.xml"))
                table_ns = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
                names = [sheet.attrib[f"{{{table_ns}}}name"] for sheet in
                         root.findall("{*}body/{*}spreadsheet/{*}table")]
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as error:
        raise ValueError("อ่านรายชื่อชีตไม่ได้ รองรับสมุดงาน XLSX และ ODS ที่ไม่เข้ารหัส") from error
    if not names:
        raise ValueError("ไม่พบชีตในสมุดงาน")
    return names


def office_to_format(input_path: str, target_format: str, sheet: int = None):
    """Convert Writer/Calc formats; CSV exports one explicitly chosen sheet."""
    from core.auto_convert import detect_file_type
    src = Path(input_path).resolve()
    if not src.is_file():
        raise ValueError("ไม่พบไฟล์เอกสาร")
    info = detect_file_type(str(src))
    family = office_family(info["ext"], info["mime"])
    target = target_format.lower().lstrip(".")
    filters = {
        "writer": {"docx": "docx:Office Open XML Text", "odt": "odt:writer8",
                   "rtf": "rtf:Rich Text Format", "txt": "txt:Text (encoded):UTF8"},
        "calc": {"xlsx": "xlsx:Calc MS Excel 2007 XML", "ods": "ods:calc8", "csv": None},
    }
    if family not in filters or target not in filters[family]:
        raise ValueError("รูปแบบเอกสารต้นทางและปลายทางไม่เข้ากัน")
    desired = src.with_suffix("."+target)
    export_filter = filters[family][target]
    if target == "csv":
        names = spreadsheet_sheet_names(str(src))
        if sheet is None:
            sheet = 1 if len(names) == 1 else select_spreadsheet_sheet(names, src.name)
            if sheet is None:
                return None  # User cancelled before creating any output.
        if not isinstance(sheet, int) or not 1 <= sheet <= len(names):
            raise ValueError(f"หมายเลขชีตต้องอยู่ระหว่าง 1 ถึง {len(names)}")
        if len(names) > 1:
            desired = src.with_name(f"{src.stem}_sheet_{sheet}.csv")
        # LibreOffice CSV tokens: delimiter, quotes, UTF-8, values, sheet, BOM.
        export_filter = f"csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,true,false,false,{sheet},false,true"
    elif sheet is not None:
        raise ValueError("--sheet ใช้ได้เฉพาะการส่งออก CSV")
    return _convert_office(str(src), target, export_filter, desired)


def _convert_office(input_path, target, export_filter, desired=None):
    src = Path(input_path).resolve()
    if not src.is_file():
        raise ValueError("ไม่พบไฟล์เอกสาร")
    output_path = get_unique_output_path(desired or src.with_suffix("."+target))

    cmd_bin = shutil.which("libreoffice") or shutil.which("soffice")
    if not cmd_bin:
        raise RuntimeError("ไม่พบ LibreOffice ในระบบ กรุณาติดตั้ง libreoffice")

    # LibreOffice chooses its own filename and may forward to an existing GUI
    # instance. Isolate its profile and output before publishing the result.
    with tempfile.TemporaryDirectory(prefix="file-to-file-office-") as temp:
        root = Path(temp)
        out_dir = root / "output"
        out_dir.mkdir()
        cmd = [cmd_bin, "-env:UserInstallation="+(root / "profile").as_uri(),
               "--headless"]
        if src.suffix.lower() == ".csv":
            cmd.append("--infilter="+_csv_input_filter(src))
        elif src.suffix.lower() in (".txt", ".md") and target in ("docx", "odt", "rtf", "txt"):
            cmd.append("--infilter=Text (encoded):UTF8")
        cmd += ["--convert-to", export_filter, str(src), "--outdir", str(out_dir)]
        run_conversion(cmd)
        if target == "csv":
            # A selected-sheet export includes the sheet name in its temporary
            # filename. Only one output is valid for this single-sheet operation.
            candidates = list(out_dir.glob("*.csv"))
            if len(candidates) != 1:
                raise RuntimeError("ไม่พบไฟล์ผลลัพธ์ CSV ของชีตที่เลือกเพียงหนึ่งไฟล์")
            rendered = candidates[0]
        else:
            rendered = out_dir / f"{src.stem}.{target}"
        require_output(rendered)
        shutil.move(str(rendered), str(output_path))
    return str(output_path)

def epub_to_pdf(input_path: str) -> str:
    """Converts EPUB ebook to PDF."""
    src = Path(input_path).resolve()
    output_path = get_unique_output_path(src.with_suffix(".pdf"))

    if shutil.which("ebook-convert"):
        run_conversion(["ebook-convert", str(src), str(output_path)], output_path)
        return str(output_path)
    elif shutil.which("pandoc"):
        run_conversion(["pandoc", str(src), "-o", str(output_path)], output_path)
        return str(output_path)
    raise RuntimeError("กรุณาติดตั้ง ebook-convert (Calibre) หรือ pandoc เพื่อแปลง EPUB")

def pdf_to_epub(input_path: str) -> str:
    """Converts PDF to EPUB ebook."""
    src = Path(input_path).resolve()
    output_path = get_unique_output_path(src.with_suffix(".epub"))

    if shutil.which("ebook-convert"):
        run_conversion(["ebook-convert", str(src), str(output_path)], output_path)
        return str(output_path)
    raise RuntimeError("PDF → EPUB ต้องใช้ ebook-convert (Calibre) ซึ่งยังไม่พร้อมใช้งาน")

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 -m core.pdf_doc <action> <file1> [file2...]")
        print("Actions: pdf_to_docx, pdf_to_png, pdf_to_jpg, images_to_pdf, doc_to_pdf, epub_to_pdf, pdf_to_epub")
        sys.exit(1)

    action = sys.argv[1]
    new_actions = {"office_to_"+target: target for target in
                   ("docx", "odt", "rtf", "txt", "xlsx", "ods", "csv")}
    sheet = None
    if action in new_actions:
        parser = argparse.ArgumentParser(description="FILE-to-file Office converter")
        parser.add_argument("--sheet", type=int, help="หมายเลขชีต เริ่มจาก 1 (CSV เท่านั้น)")
        parser.add_argument("files", nargs="+")
        args = parser.parse_args(sys.argv[2:])
        sheet, files = args.sheet, args.files
    else:
        files = sys.argv[2:]
    if action not in ("pdf_to_docx", "pdf_to_word", "pdf_to_png", "pdf_to_jpg",
                      "images_to_pdf", "doc_to_pdf", "office_to_pdf",
                      "epub_to_pdf", "pdf_to_epub") and action not in new_actions:
        show_error_dialog("FILE-to-file", f"ไม่รู้จักคำสั่งแปลงเอกสาร: {action}")
        sys.exit(1)

    send_notification("FILE-to-file: Document", f"กำลังแปลง {len(files)} ไฟล์เอกสาร...")

    success_count = 0
    errors = []

    if action == "images_to_pdf":
        try:
            out = images_to_pdf(files)
            send_notification("FILE-to-file: Document", f"รวมรูปภาพสำเร็จเป็น PDF:\n{os.path.basename(out)}")
            return
        except Exception as e:
            show_error_dialog("ข้อผิดพลาดในการรวมรูปภาพเป็น PDF", str(e))
            sys.exit(1)

    for f in files:
        if not Path(f).is_file():
            errors.append(f"{os.path.basename(f)}: ไม่พบไฟล์")
            continue
        try:
            if action in new_actions:
                out = office_to_format(f, new_actions[action], sheet=sheet)
                if out is None:
                    return
            elif action in ("pdf_to_docx", "pdf_to_word"):
                out = pdf_to_docx(f)
            elif action == "pdf_to_png":
                out = pdf_to_images(f, "png")
            elif action == "pdf_to_jpg":
                out = pdf_to_images(f, "jpg")
            elif action in ("doc_to_pdf", "office_to_pdf"):
                out = epub_to_pdf(f) if Path(f).suffix.lower() == ".epub" else office_to_pdf(f)
            elif action == "epub_to_pdf":
                out = epub_to_pdf(f)
            elif action == "pdf_to_epub":
                out = pdf_to_epub(f)
            success_count += 1
        except Exception as e:
            errors.append(f"{os.path.basename(f)}: {str(e)}")

    if errors:
        show_error_dialog("ข้อผิดพลาดในการแปลงเอกสาร", "\n".join(errors))
        sys.exit(1)
    else:
        send_notification("FILE-to-file: Document", f"แปลงเอกสารสำเร็จ {success_count} ไฟล์เรียบร้อยแล้ว")

if __name__ == "__main__":
    main()
