# Windows Installer (Windows 10/11 x64)

FILE-to-file ships a per-user Inno Setup installer (`FILE-to-file-*-windows-x64-setup.exe`) built with PyInstaller on Windows CI.

- Installs to `%LOCALAPPDATA%\Programs\FILE-to-file` without Administrator rights.
- Creates Start Menu and Windows **Send To** (`Right-click → Send to → FILE-to-file`) shortcuts, plus optional Desktop shortcut.
- Includes Python, Tk, and Pillow runtime out of the box (image conversions and image→PDF work immediately with no Python installation).
- Automatically detects optional tools on `PATH` (FFmpeg for video/audio/GIF, LibreOffice for Office formats, Poppler for PDF→images) and hides unready targets cleanly.
- Build is **unsigned** and may trigger Windows SmartScreen warnings. No firewall exceptions, antivirus exclusions, services, or startup entries are created.
- Uninstall via **Settings → Apps → FILE-to-file**; user files are never touched.
