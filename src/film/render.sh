#!/bin/bash
# Full render. Safe to re-run: finished frames are skipped.
F=$(cd "$(dirname "$0")";pwd);PY=${PY:-python};O=$1
for k in wide tall;do $PY -W ignore $F/climb.py $k $O/climb-$k 0:96 6 90;$PY -W ignore $F/niagara.py $k $O/niagara-$k 0:44 12 90;done
