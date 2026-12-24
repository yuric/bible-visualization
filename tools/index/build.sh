#!/bin/sh
# Rebuild everything in data/ from the public sources (under a minute). See README.md for the downloads.
set -e
cd "$(dirname "$0")"
for f in bsb.txt bsb_tables.tsv cross_references.txt; do [ -f "sources/$f" ] || { echo "missing tools/index/sources/$f, see tools/index/README.md"; exit 1; }; done
mkdir -p cache
python3 -I base.py
python3 -I align.py
python3 -I english.py > cache/english.log
python3 -I original.py
grep -E "assertions|corrected" cache/english.log
