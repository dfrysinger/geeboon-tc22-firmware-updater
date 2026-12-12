#!/bin/zsh
# Double-click to open the Unofficial TC22 Firmware Tool editor in your browser.
# The first run sets up a private Python environment (.venv) next to this file.
cd "${0:A:h}" || exit 1

# Inside the Mac app, steps go to its loading screen as "@status <fraction> <text>";
# in Terminal they're plain messages.
status() {
  if [[ $__CFBundleIdentifier == io.github.dfrysinger.tc22-firmware-tool ]]; then
    print -r -- "@status $1 $2"
  else
    print -r -- "$2"
  fi
}

if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -c "import unicorn, PIL" 2>/dev/null; then
  fail() {
    print "Setup failed. Check your internet connection and try again."
    [[ -t 0 ]] && read -k1 "?Press any key to close."
    exit 1
  }
  status 0.05 "Setting up Python…"
  [[ -x .venv/bin/python ]] || /usr/bin/python3 -m venv .venv || fail
  status 0.25 "Downloading the firmware emulator (unicorn)…"
  .venv/bin/python -m pip install --quiet --upgrade unicorn || fail
  status 0.7 "Downloading the image library (Pillow)…"
  .venv/bin/python -m pip install --quiet --upgrade Pillow || fail
  status 0.95 "Starting…"
fi
print "Starting the editor. Leave this window open while you use it; close it to quit."
exec .venv/bin/python -B geeboon_editor.py "$@"
