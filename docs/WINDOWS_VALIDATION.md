# Windows Installer Validation

GitHub Actions workflow `.github/workflows/windows-installer.yml` validates each build on `windows-latest`:

1. Cross-platform unit tests (`tests.test_windows_desktop`, `tests.test_format_extensions`, `tests.test_runtime_edges`).
2. Per-user Inno Setup build via `scripts/build_windows.py` with corresponding source archive and `BUILD-NOTICES.txt`.
3. Silent fresh install to a Thai + space directory path (`โปรแกรม with spaces`), Start Menu and Send To shortcut verification, HKCU uninstall registry check, installed binary `--verify-install` (real PNG→JPG and PNG→WebP conversion + native Tk GUI smoke), silent reinstall/update, silent uninstall cleanup, and user fixture preservation.
4. Microsoft Defender custom scan and SHA-256 checksums.

CI validation does not substitute for manual real-device Windows 10/11 desktop acceptance or external FFmpeg/LibreOffice verification on Windows.
