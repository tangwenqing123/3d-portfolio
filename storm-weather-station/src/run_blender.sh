#!/usr/bin/env bash
# Run a Python script in headless Blender 5.2 (factory settings) and show the useful log lines.
# usage: src/run_blender.sh <script.py> [args...]        (set TAIL=n to show more lines)
BLENDER="${BLENDER_EXE:-/d/04_工具/Blender/blender.exe}"
LOG="${LOG:-/tmp/sws_blender.log}"
"$BLENDER" -b --factory-startup --python-exit-code 1 -P "$1" -- "${@:2}" > "$LOG" 2>&1
rc=$?
grep -vE "CUEW|HIPEW|^\s*$|^Blender [0-9]|^Read |^Color man|^Read blend|Blender quit" "$LOG" | grep -vE "^[0-9:.]+ +(render|cycles|eevee) +\| (Synchron|Updating|Initialize|Loading|Compil|Building|Comput|Rendered|Sample|Waiting|Writing|Fra:)" | tail -n "${TAIL:-80}"
exit $rc
