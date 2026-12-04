#!/bin/zsh
# Run a2_arnor_extract.py on Arnor (read-only), results streamed back. Usage: a2_run_arnor.sh sources|objects
cd "$(dirname "$0")/.."
ssh -o BatchMode=yes arnor "/astro/store/shiren/mdarim/envs/fink-lsst-notebooks-py311/bin/python -B - $1" \
  < checks/a2_arnor_extract.py > arnor/a2_$1.parquet 2> arnor/a2_$1.stderr
