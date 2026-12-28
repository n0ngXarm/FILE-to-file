#!/usr/bin/env bash
# ==============================================================================
# FILE-to-file: Universal Linux Installer
# Automated setup for GNOME Nautilus Context Menu & CLI
# ==============================================================================
set -e

# Detect current project location
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
NAUTILUS_SCRIPTS_DIR="${HOME}/.local/share/nautilus/scripts"
LEGACY_DIR="${NAUTILUS_SCRIPTS_DIR}/FILE-to-file"
CONFIG_DIR="${HOME}/.config/FILE-to-file"

# Check the required runtime before changing an existing installation.
if ! command -v python3 >/dev/null 2>&1 || ! python3 -c 'from PIL import Image' >/dev/null 2>&1; then
    echo "ไม่พบ Python 3 พร้อม Pillow กรุณาเตรียม dependencies ก่อนติดตั้ง" >&2
    exit 1
fi

echo "=========================================================="
echo "          ติดตั้ง FILE-to-file Converter                  "
echo "=========================================================="
echo "โฟลเดอร์ต้นทาง: ${SCRIPT_DIR}"

# 1. Save config path
mkdir -p "${CONFIG_DIR}"
echo "${SCRIPT_DIR}" > "${CONFIG_DIR}/path.conf"

# 2. Check system prerequisites
MISSING_PKGS=()

which ffmpeg >/dev/null 2>&1 || MISSING_PKGS+=("ffmpeg")
which pdftoppm >/dev/null 2>&1 || MISSING_PKGS+=("poppler-utils (pdftoppm)")
which libreoffice >/dev/null 2>&1 || which soffice >/dev/null 2>&1 || MISSING_PKGS+=("libreoffice")
which zenity >/dev/null 2>&1 || MISSING_PKGS+=("zenity")
which notify-send >/dev/null 2>&1 || MISSING_PKGS+=("libnotify (notify-send)")

if [ ${#MISSING_PKGS[@]} -gt 0 ]; then
    echo ""
    echo "ตรวจพบโปรแกรมเสริมที่แนะนำยังไม่ได้ติดตั้ง:"
    for pkg in "${MISSING_PKGS[@]}"; do
        echo "   - $pkg"
    done
    echo ""
    echo "คำสั่งแนะนำในการติดตั้งตาม OS ของคุณ:"
    if [ -f /etc/fedora-release ] || [ -f /etc/redhat-release ]; then
        echo "   sudo dnf install -y ffmpeg poppler-utils libreoffice zenity libnotify"
    elif [ -f /etc/debian_version ] || [ -f /etc/lsb-release ]; then
        echo "   sudo apt update && sudo apt install -y ffmpeg poppler-utils libreoffice zenity libnotify-bin"
    elif [ -f /etc/arch-release ]; then
        echo "   sudo pacman -S --needed ffmpeg poppler libreoffice-fresh zenity libnotify"
    else
        echo "   กรุณาติดตั้งผ่าน Package Manager ของระบบคุณ"
    fi
    echo ""
else
    echo "เครื่องมือพื้นฐานของระบบครบถ้วนสมบูรณ์"
fi

# 3. Report optional Python backends without installing packages implicitly.
echo "กำลังตรวจสอบ Python packages..."
python3 - <<'PY'
import importlib
for module, description in (
    ('pymupdf', 'PyMuPDF: ใช้ Poppler สำรองสำหรับ PDF เป็นภาพได้'),
    ('pdf2docx', 'pdf2docx: จำเป็นสำหรับ PDF เป็น Word'),
    ('pillow_heif', 'pillow-heif: จำเป็นเมื่อเครื่องมือระบบอ่าน HEIC ไม่ได้'),
):
    try:
        importlib.import_module(module)
    except Exception:
        print('ยังไม่พร้อมใช้งาน — ' + description)
PY

# 4. Clean up legacy nested folder if present
if [ -d "${LEGACY_DIR}" ]; then
    echo "กำลังเคลียร์โฟลเดอร์เมนูรุ่นเก่า..."
    rm -rf "${LEGACY_DIR}"
fi

# 5. Copy direct 1-click Smart Auto script to Nautilus Scripts
echo "กำลังติดตั้งเมนูคลิกขวา FILE-to-file เข้าสู่ Nautilus..."
mkdir -p "${NAUTILUS_SCRIPTS_DIR}"

# Clean up any old naming variants
rm -f "${NAUTILUS_SCRIPTS_DIR}/⚡ แปลงไฟล์ (FILE-to-file)"
rm -f "${NAUTILUS_SCRIPTS_DIR}/⚡ Convert File (FILE-to-file)"
rm -f "${NAUTILUS_SCRIPTS_DIR}/⚡ Smart Auto Convert"

cp -f "${SCRIPT_DIR}/scripts/FILE-to-file" "${NAUTILUS_SCRIPTS_DIR}/"

# Set executable permissions
chmod +x "${NAUTILUS_SCRIPTS_DIR}/FILE-to-file"
chmod +x "${SCRIPT_DIR}/scripts/run_action.sh"
chmod +x "${SCRIPT_DIR}/install.sh"
chmod +x "${SCRIPT_DIR}/uninstall.sh"

# 6. Install Desktop Application launcher with custom icon
APP_DIR="${HOME}/.local/share/applications"
mkdir -p "${APP_DIR}"
DESKTOP_PYTHON="$(command -v python3)"
if [ -x "${SCRIPT_DIR}/.venv/bin/python" ]; then
    DESKTOP_PYTHON="${SCRIPT_DIR}/.venv/bin/python"
fi
DESKTOP_ICON="applications-utilities"
if [ -f "${SCRIPT_DIR}/assets/logo.png" ]; then
    DESKTOP_ICON="${SCRIPT_DIR}/assets/logo.png"
fi
cat << EOF > "${APP_DIR}/file-to-file.desktop"
[Desktop Entry]
Version=1.0
Type=Application
Name=FILE-to-file
GenericName=Offline File Converter
Comment=แปลงไฟล์รูปภาพ PDF เอกสาร วิดีโอ เสียง และ GIF ออฟไลน์ 100%
Exec=${DESKTOP_PYTHON} ${SCRIPT_DIR}/app.py %F
Icon=${DESKTOP_ICON}
Terminal=false
Categories=Utility;Office;AudioVideo;
StartupNotify=true
Keywords=convert;file;pdf;image;video;audio;แปลงไฟล์;
EOF
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "${APP_DIR}" 2>/dev/null || true
fi

echo "=========================================================="
echo "ติดตั้งสำเร็จเรียบร้อยแล้ว"
echo "คำสั่งถูกติดตั้งไว้ที่: ${NAUTILUS_SCRIPTS_DIR}/FILE-to-file"
echo ""
echo "วิธีใช้งานใน 1 คลิก:"
echo "1. เปิดโปรแกรมจัดการไฟล์ (Nautilus)"
echo "2. คลิกขวาที่ไฟล์ใดก็ได้"
echo "3. เลือก 'Scripts' -> 'FILE-to-file'"
echo "4. หน้าต่าง Smart Auto UI จะเปิดขึ้นมาให้เลือกฟอร์แมตและกดแปลงได้ทันที"
echo "=========================================================="

if which notify-send >/dev/null 2>&1; then
    notify-send -a "FILE-to-file" -i "dialog-information" "FILE-to-file" "ติดตั้งเมนูคลิกขวาเรียบร้อยแล้ว พร้อมใช้งานทันที"
fi
