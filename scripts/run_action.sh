#!/usr/bin/env bash
# FILE-to-file portable runner
set -e

if [ "$#" -lt 2 ]; then
    echo "Usage: run_action.sh <module> <action> [file ...]" >&2
    exit 2
fi
MODULE="$1"
ACTION="$2"
shift 2

# Dynamically resolve project directory
if [ -n "$FILE_TO_FILE_HOME" ] && [ -d "$FILE_TO_FILE_HOME" ]; then
    PROJECT_DIR="$FILE_TO_FILE_HOME"
elif [ -f "${HOME}/.config/FILE-to-file/path.conf" ] && [ -d "$(cat "${HOME}/.config/FILE-to-file/path.conf")" ]; then
    PROJECT_DIR="$(cat "${HOME}/.config/FILE-to-file/path.conf")"
elif [ -d "${HOME}/.local/share/FILE-to-file" ]; then
    PROJECT_DIR="${HOME}/.local/share/FILE-to-file"
else
    DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    PROJECT_DIR="$(cd "${DIR}/.." && pwd)"
fi

export PYTHONPATH="${PROJECT_DIR}:${PYTHONPATH}"

# Gather files
FILES=()
if [ "$#" -gt 0 ]; then
    FILES=("$@")
elif [ -n "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS" ]; then
    while IFS= read -r line; do
        [ -n "$line" ] && FILES+=("$line")
    done <<< "$NAUTILUS_SCRIPT_SELECTED_FILE_PATHS"
fi

if [ ${#FILES[@]} -eq 0 ]; then
    if which notify-send >/dev/null 2>&1; then
        notify-send -a "FILE-to-file" "⚠️ กรุณาเลือกไฟล์ก่อนกดใช้งาน"
    fi
    exit 1
fi

# Keep relative command-line paths valid when loading modules from the project.
for i in "${!FILES[@]}"; do
    if [[ "${FILES[$i]}" != /* ]]; then
        FILES[$i]="${PWD}/${FILES[$i]}"
    fi
done
cd "$PROJECT_DIR"

PYTHON_BIN="${FILE_TO_FILE_PYTHON:-python3}"
if [ -z "$FILE_TO_FILE_PYTHON" ] && [ -x "${PROJECT_DIR}/.venv/bin/python" ]; then
    SYSTEM_PYTHON="$(command -v python3 2>/dev/null || true)"
    if [ -z "$SYSTEM_PYTHON" ] || [ "$SYSTEM_PYTHON" = "/usr/bin/python3" ] || [ "$SYSTEM_PYTHON" = "/bin/python3" ]; then
        PYTHON_BIN="${PROJECT_DIR}/.venv/bin/python"
    fi
fi

exec "$PYTHON_BIN" -m "${MODULE}" "${ACTION}" "${FILES[@]}"
