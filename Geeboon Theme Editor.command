#!/bin/zsh
# Double-click to open the Geeboon TC22 theme editor in your browser.
# The first run sets up a private Python environment (.venv) next to this file.
cd "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]] || ! .venv/bin/python -c "import unicorn, PIL" 2>/dev/null; then
  print "First run: installing the editor's Python packages (unicorn, Pillow) into .venv…"
  if ! { [[ -x .venv/bin/python ]] || /usr/bin/python3 -m venv .venv } \
      || ! .venv/bin/python -m pip install --quiet --upgrade unicorn Pillow; then
    print "Setup failed. Check your internet connection and try again."
    read -k1 "?Press any key to close."
    exit 1
  fi
fi
print "Starting the editor. Leave this window open while you use it; close it to quit."
exec .venv/bin/python -B geeboon_editor.py "$@"
