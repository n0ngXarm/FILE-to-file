#!/usr/bin/env python3
"""Desktop entrypoint for FILE-to-file (Windows Setup.exe and direct GUI launch)."""
import os
import sys
from pathlib import Path

__version__ = "1.2.0"


def _verify_install(folder: Path):
    from PIL import Image
    from core.auto_convert import execute_conversion
    from core.windows_gui import main as gui_main

    source = folder / "ทดสอบ รูปภาพ.png"
    Image.new("RGBA", (64, 48), (16, 121, 115, 220)).save(source)

    jpg_outputs, jpg_errors = execute_conversion("core.image_converter", "to_jpg", [str(source)])
    if jpg_errors or not jpg_outputs:
        raise RuntimeError(f"JPG conversion failed: {jpg_errors}")
    with Image.open(jpg_outputs[0]) as img:
        assert img.format == "JPEG", img.format
        assert img.size == (64, 48), img.size

    webp_outputs, webp_errors = execute_conversion("core.image_converter", "to_webp", [str(source)])
    if webp_errors or not webp_outputs:
        raise RuntimeError(f"WebP conversion failed: {webp_errors}")
    with Image.open(webp_outputs[0]) as img:
        assert img.format == "WEBP", img.format

    gui_main([str(source)], smoke=True)
    (folder / "verified.txt").write_text("ok", encoding="utf-8")


def main():
    try:
        if "--verify-install" in sys.argv:
            idx = sys.argv.index("--verify-install")
            _verify_install(Path(sys.argv[idx + 1]))
            return 0
        from core.windows_gui import main as gui_main
        smoke = "--smoke-test" in sys.argv
        paths = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
        gui_main(paths, smoke=smoke)
        return 0
    except Exception:
        import traceback
        destination = os.environ.get("WINDOWS_APP_DIAGNOSTICS")
        if destination:
            Path(destination).write_text(traceback.format_exc(), encoding="utf-8")
            sys.exit(1)
        raise


if __name__ == "__main__":
    sys.exit(main())
