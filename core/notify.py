import shutil
import subprocess
import os
import sys

def send_notification(title: str, message: str, urgency: str = "normal", icon: str = "dialog-information"):
    """
    Sends a desktop notification using notify-send if available.
    """
    if shutil.which("notify-send"):
        try:
            subprocess.run(
                [
                    "notify-send",
                    "-a", "FILE-to-file",
                    "-u", urgency,
                    "-i", icon,
                    title,
                    message
                ],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=5
            )
        except Exception:
            pass

def show_error_dialog(title: str, message: str):
    """
    Shows an error popup dialog using zenity if available.
    """
    print(f"{title}: {message}", file=sys.stderr)
    if shutil.which("zenity") and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        try:
            subprocess.run(
                ["zenity", "--error", "--no-markup", f"--title={title}", f"--text={message}", "--timeout=10"],
                check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=15
            )
        except Exception:
            pass
    send_notification(title, message, urgency="critical", icon="dialog-error")
