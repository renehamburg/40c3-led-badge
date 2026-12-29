#!/bin/sh
# Laedt das Upload-Tool von FOSSASIA (GPL-2.0, gehoert nicht zu diesem Repo) nach vendor/badge.
# Fester Stand, damit Aenderungen dort die App nicht unbemerkt kaputt machen.
REPO=https://github.com/fossasia/led-name-badge-ls32
COMMIT=ce2ff5c370d4a9d8b1b6a8c0060eea2029484f2d
cd "$(dirname "$0")" || exit 1

[ -f vendor/badge/led-badge-11x44.py ] && exit 0
command -v git >/dev/null || { echo "git fehlt. Alternativ $REPO nach vendor/badge entpacken."; exit 1; }
[ ! -e vendor/badge ] || { echo "vendor/badge ist unvollstaendig. Bitte diesen Ordner loeschen und neu starten."; exit 1; }
echo "Lade das FOSSASIA-Upload-Tool nach vendor/badge ..."
rm -rf vendor/badge.tmp && mkdir -p vendor &&
  git clone -q "$REPO" vendor/badge.tmp && git -C vendor/badge.tmp checkout -q "$COMMIT" &&
  mv vendor/badge.tmp vendor/badge || { echo "Download fehlgeschlagen. Internet?"; exit 1; }
