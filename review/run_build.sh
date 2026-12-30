#!/bin/bash
set -euo pipefail
python prepare_source.py
python reader/scripts/export_book_private.py --output regular
cp regular/open-music-theory-static.pdf pdf.pdf
python build_reader.py
(cd site && zip -q -r ../site.zip .)
cp public_mobile_layout.py reader/scripts/export_book_mobile_layout.py
python mobile_export.py
cp result/open-music-theory-static.pdf mobile.pdf
python png_pack.py
i=0
for f in OMT-private-mobile-chapters-*.zip; do i=$((i+1)); mv "$f" "v$i.zip"; done
python build_public.py

python finish_compat.py
python scrub_release.py
python enhance_site.py
python audit_release.py
