import os
import sys
import shutil
import subprocess
from pathlib import Path
from core.notify import send_notification, show_error_dialog
from core.utils import get_unique_output_path, run_conversion

def _check_ffmpeg():
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ไม่พบคำสั่ง 'ffmpeg' ในระบบ กรุณาติดตั้ง ffmpeg ก่อนใช้งาน")

def video_to_mp4(input_path: str) -> str:
    return video_to_format(input_path, "mp4")

def video_to_format(input_path: str, fmt: str = "mp4") -> str:
    _check_ffmpeg()
    fmt = fmt.lower().lstrip(".")
    if fmt not in ("mp4", "mkv", "mov", "avi"):
        raise ValueError("รองรับวิดีโอเป้าหมาย MP4, MKV, MOV และ AVI")
    src = Path(input_path).resolve()
    output_path = src.with_suffix(f".{fmt}")
    if output_path == src:
        output_path = src.with_name(f"{src.stem}_converted.{fmt}")
    output_path = get_unique_output_path(output_path)

    if fmt == "avi":
        codecs = ["-c:v", "mpeg4", "-q:v", "2", "-c:a", "libmp3lame", "-q:a", "2"]
    else:
        codecs = ["-c:v", "libx264", "-preset", "fast", "-crf", "22",
                  "-c:a", "aac", "-b:a", "192k"]
    if fmt != "mp4":
        codecs += ["-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-pix_fmt", "yuv420p"]
    cmd = ["ffmpeg", "-y", "-i", str(src)] + codecs + [str(output_path)]
    run_conversion(cmd, output_path)
    return str(output_path)

def video_to_mp3(input_path: str) -> str:
    _check_ffmpeg()
    src = Path(input_path).resolve()
    output_path = get_unique_output_path(src.with_suffix(".mp3"))
    cmd = [
        "ffmpeg", "-y", "-i", str(src),
        "-vn", "-c:a", "libmp3lame", "-q:a", "2",
        str(output_path)
    ]
    run_conversion(cmd, output_path)
    return str(output_path)

def audio_to_format(input_path: str, fmt: str = "mp3") -> str:
    _check_ffmpeg()
    src = Path(input_path).resolve()
    output_path = src.with_suffix(f".{fmt.lower()}")
    if output_path == src:
        output_path = src.with_name(f"{src.stem}_converted.{fmt.lower()}")
    output_path = get_unique_output_path(output_path)

    fmt_lower = fmt.lower()
    if fmt_lower == "mp3":
        codec = ["-c:a", "libmp3lame", "-q:a", "2"]
    elif fmt_lower == "wav":
        codec = ["-c:a", "pcm_s16le"]
    elif fmt_lower == "ogg":
        codec = ["-c:a", "libvorbis", "-q:a", "5"]
    elif fmt_lower == "aac":
        codec = ["-c:a", "aac", "-b:a", "192k"]
    elif fmt_lower == "m4a":
        codec = ["-c:a", "aac", "-b:a", "192k"]
    elif fmt_lower == "flac":
        codec = ["-c:a", "flac"]
    elif fmt_lower == "opus":
        codec = ["-c:a", "libopus", "-b:a", "128k", "-vbr", "on"]
    else:
        codec = []

    cmd = ["ffmpeg", "-y", "-i", str(src), "-vn"] + codec + [str(output_path)]
    run_conversion(cmd, output_path)
    return str(output_path)

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 -m core.video_audio <action> <file1> [file2...]")
        print("Actions: to_mp4, to_mkv, to_mov, to_avi, to_mp3, to_wav, to_ogg, to_aac, to_m4a, to_flac, to_opus")
        sys.exit(1)

    action = sys.argv[1]
    files = sys.argv[2:]
    if action not in ("to_mp4", "mov_to_mp4", "to_mp3", "video_to_mp3",
                      "audio_to_mp3", "to_wav", "to_ogg", "to_aac", "to_m4a",
                      "to_flac", "to_opus", "to_mkv", "to_mov", "to_avi"):
        show_error_dialog("FILE-to-file", f"ไม่รู้จักคำสั่งแปลงสื่อ: {action}")
        sys.exit(1)

    send_notification("FILE-to-file: Media", f"กำลังแปลง {len(files)} ไฟล์...")

    success_count = 0
    errors = []

    for f in files:
        if not Path(f).is_file():
            errors.append(f"{os.path.basename(f)}: ไม่พบไฟล์")
            continue
        try:
            if action in ("to_mp4", "mov_to_mp4"):
                out = video_to_mp4(f)
            elif action in ("to_mkv", "to_mov", "to_avi"):
                out = video_to_format(f, action[3:])
            elif action in ("to_mp3", "video_to_mp3", "audio_to_mp3"):
                out = video_to_mp3(f)
            elif action == "to_wav":
                out = audio_to_format(f, "wav")
            elif action == "to_ogg":
                out = audio_to_format(f, "ogg")
            elif action == "to_aac":
                out = audio_to_format(f, "aac")
            else:
                out = audio_to_format(f, action.replace("to_", ""))
            success_count += 1
        except Exception as e:
            errors.append(f"{os.path.basename(f)}: {str(e)}")

    if errors:
        show_error_dialog("ข้อผิดพลาดในการแปลงไฟล์", "\n".join(errors))
        sys.exit(1)
    else:
        send_notification("FILE-to-file: Media", f"แปลงสำเร็จ {success_count} ไฟล์เรียบร้อยแล้ว")

if __name__ == "__main__":
    main()
