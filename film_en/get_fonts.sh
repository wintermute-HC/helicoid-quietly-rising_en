#!/bin/bash
# get_fonts.sh: puts the fonts used by the English version into film_en/fonts (fonts are not bundled in this repository).
#   TeX Gyre Heros (Helvetica-style, GUST Font License) from the Ubuntu package fonts-texgyre,
#   Workbench (Amiga-style, SIL Open Font License) from the official Google Fonts repository.
set -e
D=$(cd "$(dirname "$0")" && pwd)/fonts; mkdir -p "$D"
command -v fc-list >/dev/null && fc-list | grep -q texgyreheros-regular || apt-get install -y -qq fonts-texgyre
for w in regular bold; do cp "$(fc-list | grep -i "texgyreheros-$w.otf" | head -1 | cut -d: -f1)" "$D/texgyreheros-$w.otf"; done
curl -sfL -o "$D/Workbench.ttf" "https://raw.githubusercontent.com/google/fonts/main/ofl/workbench/Workbench%5BBLED,SCAN%5D.ttf"
curl -sfL -o "$D/Workbench-OFL.txt" "https://raw.githubusercontent.com/google/fonts/main/ofl/workbench/OFL.txt"
ls -l "$D"
