import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

SCRIPTS = {
    "1_Video_and_Audio": [
        ("Video to MP4", "core.video_audio", "to_mp4"),
        ("Video to MKV", "core.video_audio", "to_mkv"),
        ("Video to MOV", "core.video_audio", "to_mov"),
        ("Video to AVI", "core.video_audio", "to_avi"),
        ("Video to MP3", "core.video_audio", "to_mp3"),
        ("Audio to MP3", "core.video_audio", "to_mp3"),
        ("Audio to WAV", "core.video_audio", "to_wav"),
        ("Audio to OGG", "core.video_audio", "to_ogg"),
        ("Audio to FLAC", "core.video_audio", "to_flac"),
        ("Audio to OPUS", "core.video_audio", "to_opus"),
        ("Audio to M4A", "core.video_audio", "to_m4a"),
        ("Audio to AAC", "core.video_audio", "to_aac"),
        ("MOV to MP4", "core.video_audio", "mov_to_mp4"),
    ],
    "2_Image": [
        ("Image to PNG", "core.image_converter", "to_png"),
        ("Image to JPG", "core.image_converter", "to_jpg"),
        ("Image to WebP", "core.image_converter", "to_webp"),
        ("Image to ICO", "core.image_converter", "to_ico"),
        ("Image to TIFF", "core.image_converter", "to_tiff"),
        ("Image to BMP", "core.image_converter", "to_bmp"),
        ("Image to TGA", "core.image_converter", "to_tga"),
        ("Image to JPEG2000", "core.image_converter", "to_jp2"),
        ("WEBP to PNG", "core.image_converter", "webp_to_png"),
        ("JFIF to PNG", "core.image_converter", "jfif_to_png"),
        ("HEIC to JPG", "core.image_converter", "heic_to_jpg"),
        ("HEIC to PNG", "core.image_converter", "heic_to_png"),
        ("SVG to PNG", "core.image_converter", "svg_to_png"),
        ("PNG to SVG", "core.image_converter", "to_svg"),
    ],
    "3_PDF_and_Documents": [
        ("PDF to Word (DOCX)", "core.pdf_doc", "pdf_to_docx"),
        ("PDF to Images (PNG)", "core.pdf_doc", "pdf_to_png"),
        ("PDF to Images (JPG)", "core.pdf_doc", "pdf_to_jpg"),
        ("Images to PDF", "core.pdf_doc", "images_to_pdf"),
        ("Office Doc to PDF", "core.pdf_doc", "doc_to_pdf"),
        ("Office to DOCX", "core.pdf_doc", "office_to_docx"),
        ("Office to ODT", "core.pdf_doc", "office_to_odt"),
        ("Office to RTF", "core.pdf_doc", "office_to_rtf"),
        ("Office to TXT", "core.pdf_doc", "office_to_txt"),
        ("Spreadsheet to XLSX", "core.pdf_doc", "office_to_xlsx"),
        ("Spreadsheet to ODS", "core.pdf_doc", "office_to_ods"),
        ("Spreadsheet to CSV", "core.pdf_doc", "office_to_csv"),
        ("EPUB to PDF", "core.pdf_doc", "epub_to_pdf"),
        ("PDF to EPUB", "core.pdf_doc", "pdf_to_epub"),
    ],
    "4_GIF": [
        ("Video to GIF", "core.gif_converter", "video_to_gif"),
        ("GIF to MP4", "core.gif_converter", "gif_to_mp4"),
        ("Images to Animated GIF", "core.gif_converter", "images_to_gif"),
        ("GIF to APNG", "core.gif_converter", "gif_to_apng"),
        ("APNG to GIF", "core.gif_converter", "apng_to_gif"),
    ]
}

def generate():
    for category, items in SCRIPTS.items():
        cat_dir = BASE_DIR / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        for name, module, action in items:
            script_path = cat_dir / name
            content = f"""#!/usr/bin/env bash
# Dynamically locate FILE-to-file runner
CONF="${{HOME}}/.config/FILE-to-file/path.conf"
if [ -f "$CONF" ]; then
    PROJECT_DIR="$(cat "$CONF")"
    RUNNER="${{PROJECT_DIR}}/scripts/run_action.sh"
else
    RUNNER="${{HOME}}/.local/share/FILE-to-file/scripts/run_action.sh"
fi

exec "$RUNNER" "{module}" "{action}" "$@"
"""
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(content)
            os.chmod(script_path, 0o755)

    # Generate Smart Auto Convert script
    auto_script = BASE_DIR / "FILE-to-file"
    auto_content = """#!/usr/bin/env bash
CONF="${HOME}/.config/FILE-to-file/path.conf"
if [ -f "$CONF" ]; then
    PROJECT_DIR="$(cat "$CONF")"
    RUNNER="${PROJECT_DIR}/scripts/run_action.sh"
else
    RUNNER="${HOME}/.local/share/FILE-to-file/scripts/run_action.sh"
fi

exec "$RUNNER" "core.auto_convert" "auto" "$@"
"""
    with open(auto_script, "w", encoding="utf-8") as f:
        f.write(auto_content)
    os.chmod(auto_script, 0o755)
    print("All scripts generated with dynamic path resolution.")

if __name__ == "__main__":
    generate()
