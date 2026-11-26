import os
import subprocess
from pathlib import Path


def office_family(ext: str, mime: str = ""):
    """Choose only compatible Writer/Calc exports for an Office input."""
    ext = ext.lower().lstrip(".")
    if mime in ("application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "application/vnd.oasis.opendocument.text", "application/msword",
                "application/rtf", "text/rtf"):
        return "writer"
    if mime in ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                "application/vnd.oasis.opendocument.spreadsheet"):
        return "calc"
    if mime in ("application/vnd.openxmlformats-officedocument.presentationml.presentation",
                "application/vnd.oasis.opendocument.presentation", "application/vnd.ms-powerpoint"):
        return None
    if ext in ("xlsx", "ods", "csv"):
        return "calc"
    if ext in ("docx", "doc", "odt", "rtf", "txt", "md"):
        return "writer"
    if mime == "text/csv":
        return "calc"
    if mime in ("text/plain", "text/markdown"):
        return "writer"
    return "writer" if mime in ("text/plain", "text/markdown") else None


def require_output(path) -> str:
    """Reject converters that exit successfully without creating a usable file."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size == 0:
        raise RuntimeError(f"ไม่พบไฟล์ผลลัพธ์จากการแปลง: {path.name}")
    return str(path)


def run_conversion(command, output_path=None):
    """Keep converter diagnostics and remove incomplete output on failure."""
    try:
        result = subprocess.run(command, check=True, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
        if output_path is not None:
            require_output(output_path)
        return result
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        if output_path is not None:
            Path(output_path).unlink(missing_ok=True)
        detail = getattr(error, "stderr", None)
        if isinstance(detail, bytes):
            detail = detail.decode("utf-8", errors="replace")
        raise RuntimeError((detail or str(error)).strip()) from error

def get_unique_output_path(desired_path: Path, overwrite: bool = False) -> Path:
    """
    Returns a unique file path. If desired_path already exists and overwrite is False,
    appends _1, _2, etc., before the suffix to avoid accidental data loss.
    """
    if overwrite or not desired_path.exists():
        return desired_path

    parent = desired_path.parent
    stem = desired_path.stem
    suffix = desired_path.suffix

    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
