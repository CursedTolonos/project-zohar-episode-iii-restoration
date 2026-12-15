#!/bin/bash
set -eu
echo "Episode III Restoration Builder by CursedTolonos"
cd "$(dirname "$0")"
python=""
for v in 3.14 3.13 3.12; do
    for candidate in "/Library/Frameworks/Python.framework/Versions/$v/bin/python$v" "python$v"; do
        if "$candidate" -c 'import tkinter, venv' 2>/dev/null; then
            python="$candidate"
            break 2
        fi
    done
done
if [ -z "$python" ]; then
    echo "Install Python 3.14 with Tk from python.org, then reopen this launcher."
    exit 1
fi
arch=$("$python" -c 'import platform,sys; print(platform.machine(),sys.version_info.minor,sep="-")')
envdir="$HOME/Library/Application Support/Episode-III-Builder/1.0.0-$arch"
if [ ! -x "$envdir/bin/python" ]; then
    "$python" -m venv "$envdir"
fi
if ! cmp -s requirements.txt "$envdir/installed.txt"; then
    echo "Setting up the builder for the first time..."
    "$envdir/bin/python" -m pip install --only-binary=:all: -r requirements.txt
    cp requirements.txt "$envdir/installed.txt"
fi
exec "$envdir/bin/python" gui.py "$@"
