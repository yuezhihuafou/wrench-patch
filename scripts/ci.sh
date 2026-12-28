#!/usr/bin/env bash
set -euo pipefail
export PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1 SOURCE_DATE_EPOCH=1704067200
python3 -m unittest discover -s tests -v
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
python3 -m pip wheel --no-index --no-deps --no-build-isolation -w dist .
python3 -m pip install --no-compile --no-index --no-deps --target "$stage/site" dist/wrench_patch-0.1.0-*.whl
root=$PWD
cd "$stage"
export PYTHONPATH="$stage/site"
python3 -m wrenchpatch scan "$root/examples/left.json" > result.json
python3 -c 'import json; r=json.load(open("result.json")); assert (r["max_ok_nmm"],r["first_conflict_nmm"]) == (4,6)'
python3 -m wrenchpatch demo --out demo.html
cmp demo.html "$root/wrench-demo.html"
