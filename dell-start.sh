#!/bin/sh
set -eu
cd "$(dirname "$0")"
dc() { docker compose -f compose.dell.yaml "$@"; }
python3 dell.py
dc config -q
dc build lightgbm
dc run --rm --no-deps --entrypoint python lightgbm -c '
import sys
sys.path.insert(0,"/low")
from DellModels import DellLight, DellXGB, DellCat
import catboost, lightgbm, xgboost
'
dc up -d --build
dc ps
