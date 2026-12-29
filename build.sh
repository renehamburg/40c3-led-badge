#!/bin/sh
# Baut die App fuer genau das System, auf dem das Skript laeuft (Ergebnis in dist/).
# Alles Noetige landet voruebergehend in .build und wird danach geloescht. Installiert wird nichts.
cd "$(dirname "$0")" || exit 1
./fetch-tool.sh || exit 1
[ "$(uname -s)" = Darwin ] && USB_PKG=hidapi || USB_PKG=pyusb
export PYINSTALLER_CONFIG_DIR="$PWD/.build/cache"
rm -rf .build && python3 -m venv .build/venv &&
  .build/venv/bin/pip install -q --no-cache-dir pillow bleak "$USB_PKG" pyinstaller &&
  .build/venv/bin/pyinstaller --noconfirm --log-level ERROR --distpath .build/dist --workpath .build/work badge.spec || exit 1
[ "$(uname -s)" = Darwin ] && APP=.build/dist/40C3-Badge.app/Contents/MacOS/40c3-badge || APP=.build/dist/40c3-badge
"$APP" --check || exit 1
mkdir -p dist
if [ "$(uname -s)" = Darwin ]; then
  rm -rf dist/40C3-Badge.app && mv .build/dist/40C3-Badge.app dist/
else
  mv -f .build/dist/40c3-badge dist/
fi && rm -rf .build && echo "Fertig: $PWD/dist"
