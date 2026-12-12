#!/bin/sh
# Unofficial TC22 Firmware Tool for Linux: sets up Python on first run, then opens the editor in your browser.
#
#   ./tc22-firmware-tool.sh              run the editor
#   ./tc22-firmware-tool.sh --install    add "Unofficial TC22 Firmware Tool" to your applications menu
#   ./tc22-firmware-tool.sh --uninstall  remove it again
set -u
here=$(cd "$(dirname "$0")" && pwd)
port=8765
data_home="${XDG_DATA_HOME:-$HOME/.local/share}"
desktop_file="$data_home/applications/tc22-firmware-tool.desktop"
icon_sizes="16 24 32 48 64 128 256 512"

case "${1:-}" in
  --install)
    mkdir -p "$(dirname "$desktop_file")"
    # Install each hand-tuned size into the icon theme so menus pick the sharp one.
    for size in $icon_sizes; do
      mkdir -p "$data_home/icons/hicolor/${size}x${size}/apps"
      cp "$here/icons/png/$size.png" "$data_home/icons/hicolor/${size}x${size}/apps/tc22-firmware-tool.png"
    done
    # Exec quotes the path, which may contain spaces; Terminal shows first-run setup and keeps
    # the editor running until that window is closed.
    cat > "$desktop_file" <<EOF
[Desktop Entry]
Type=Application
Name=Unofficial TC22 Firmware Tool
Comment=Customize and send firmware to a Geeboon TC22 soldering station
Exec="$here/tc22-firmware-tool.sh"
Icon=tc22-firmware-tool
Terminal=true
Categories=Utility;Electronics;
EOF
    command -v update-desktop-database >/dev/null && update-desktop-database "$(dirname "$desktop_file")" 2>/dev/null
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -t "$data_home/icons/hicolor" 2>/dev/null
    echo "Added Unofficial TC22 Firmware Tool to your applications menu."
    exit 0 ;;
  --uninstall)
    rm -f "$desktop_file"
    for size in $icon_sizes; do
      rm -f "$data_home/icons/hicolor/${size}x${size}/apps/tc22-firmware-tool.png"
    done
    echo "Removed Unofficial TC22 Firmware Tool from your applications menu."
    exit 0 ;;
  "") ;;
  *) echo "usage: $0 [--install | --uninstall]" >&2; exit 2 ;;
esac

cd "$here" || exit 1

# Already running (another window, say): just show it.
if python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:$port/settings', timeout=1)" 2>/dev/null; then
  echo "The editor is already running; opening it."
  xdg-open "http://127.0.0.1:$port/" >/dev/null 2>&1
  exit 0
fi

fail() {
  echo
  echo "$1"
  printf "Press Enter to close. "
  read -r _
  exit 1
}

if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c "import unicorn, PIL" 2>/dev/null; then
  command -v python3 >/dev/null || fail "Python 3 is needed. Install it with your package manager (for example: sudo apt install python3)."
  echo "First run: setting up Python (a minute or two)…"
  if [ ! -x .venv/bin/python ]; then
    rm -rf .venv
    python3 -m venv .venv || fail "Couldn't create a Python environment. On Debian or Ubuntu: sudo apt install python3-venv"
  fi
  echo "Downloading the firmware emulator (unicorn) and image library (Pillow)…"
  .venv/bin/python -m pip install --quiet --upgrade unicorn Pillow || fail "Setup failed. Check your internet connection and try again."
fi

echo "Starting the editor. Leave this window open while you use it; close it to quit."
exec .venv/bin/python -B geeboon_editor.py --port "$port"
