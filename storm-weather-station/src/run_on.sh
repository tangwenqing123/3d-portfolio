#!/usr/bin/env bash
# run a python script on an existing .blend:  src/run_on.sh file.blend script.py [args]
BLENDER="${BLENDER_EXE:-/d/04_工具/Blender/blender.exe}"
LOG="${LOG:-/tmp/sws_blender.log}"
"$BLENDER" -b "$1" --python-exit-code 1 -P "$2" -- "${@:3}" > "$LOG" 2>&1; rc=$?
grep -vE "^(Fra:|.*Sampling .*Sample|\s*$)" "$LOG" | tail -n "${TAIL:-40}"; exit $rc
