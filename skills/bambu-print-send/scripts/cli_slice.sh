#!/bin/sh
# Slice one plate of a 3MF with the Bambu Studio CLI, for checking numbers only.
# Never send the result to a printer: real jobs are sliced and sent from the GUI.
#
# usage: sh cli_slice.sh WORKDIR MACHINE.json PROCESS.json FILAMENTS INPUT.3mf [PLATE]
#
#   WORKDIR    a fresh scratch folder for this run (created if missing)
#   MACHINE    flattened machine preset   (flatten_preset.py)
#   PROCESS    flattened process preset   (flatten_preset.py, overlay_author_diffs.py, set_preset_keys.py)
#   FILAMENTS  flattened filament presets joined with ';': one per filament slot in the project,
#              or a single preset to use for every slot
#   INPUT      the .3mf (or .stl) to slice
#   PLATE      plate number, default 1; 0 slices every plate
#
# Output: WORKDIR/out/result.json, WORKDIR/out/plate_N.gcode, WORKDIR/out/<input name>.gcode.3mf,
# and the CLI log in WORKDIR/log.txt. Read them with slice_report.py.
#
# Uses /Applications/BambuStudio.app/Contents/MacOS/BambuStudio unless BAMBU_STUDIO_BIN is set.
# Keeps the CLI away from the user's real configuration: an empty --datadir, TMPDIR and the
# working directory are all inside WORKDIR (the CLI writes result.json into the current directory).

set -eu
set -f   # no globbing when splitting the filament list

if [ $# -lt 5 ] || [ $# -gt 6 ]; then
  sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi

BIN="${BAMBU_STUDIO_BIN:-/Applications/BambuStudio.app/Contents/MacOS/BambuStudio}"
[ -x "$BIN" ] || { echo "Bambu Studio executable not found: $BIN (set BAMBU_STUDIO_BIN)" >&2; exit 2; }

abspath() {
  case "$1" in
    /*) printf '%s' "$1" ;;
    *)  printf '%s/%s' "$PWD" "$1" ;;
  esac
}

WORK=$(abspath "$1")
MACHINE=$(abspath "$2")
PROCESS=$(abspath "$3")
INPUT=$(abspath "$5")
PLATE="${6:-1}"

FILAMENTS=""
old_ifs=$IFS
IFS=';'
for f in $4; do
  [ -n "$f" ] || continue
  FILAMENTS="${FILAMENTS:+$FILAMENTS;}$(abspath "$f")"
done
IFS=$old_ifs

for f in "$MACHINE" "$PROCESS" "$INPUT"; do
  [ -f "$f" ] || { echo "missing file: $f" >&2; exit 2; }
done
old_ifs=$IFS
IFS=';'
for f in $FILAMENTS; do
  [ -f "$f" ] || { echo "missing filament preset: $f" >&2; exit 2; }
done
IFS=$old_ifs

# The CLI needs one filament preset per filament slot in the project. A single preset is
# repeated to the slot count; any other count that does not match is refused, because a
# short list silently leaves the remaining slots on the project's own filament.
case "$INPUT" in
  *.3mf|*.3MF)
    SLOTS=$(python3 -I -c 'import json,sys,zipfile
try:
    ps = json.loads(zipfile.ZipFile(sys.argv[1]).read("Metadata/project_settings.config"))
    print(len(ps.get("filament_settings_id") or []))
except Exception:
    print(0)' "$INPUT")
    GIVEN=$(printf '%s' "$FILAMENTS" | awk -F';' '{print NF}')
    if [ "$SLOTS" -gt 1 ] && [ "$GIVEN" -eq 1 ]; then
      ONE=$FILAMENTS
      i=1
      while [ "$i" -lt "$SLOTS" ]; do FILAMENTS="$FILAMENTS;$ONE"; i=$((i + 1)); done
      echo "note: one filament preset given; repeated for all $SLOTS filament slots in the project" >&2
    elif [ "$SLOTS" -gt 0 ] && [ "$GIVEN" -ne "$SLOTS" ]; then
      echo "the project has $SLOTS filament slots but $GIVEN filament presets were given; give one or exactly $SLOTS" >&2
      exit 2
    fi
    ;;
esac

NAME=$(basename "$INPUT")
NAME=${NAME%.*}

mkdir -p "$WORK/tmp" "$WORK/datadir" "$WORK/out"
cd "$WORK"

rc=0
TMPDIR="$WORK/tmp" "$BIN" \
  --datadir "$WORK/datadir" --debug 3 \
  --load-settings "$MACHINE;$PROCESS" \
  --load-filaments "$FILAMENTS" \
  --slice "$PLATE" \
  --outputdir "$WORK/out" \
  --export-3mf "$NAME.gcode.3mf" \
  "$INPUT" > "$WORK/log.txt" 2>&1 || rc=$?

echo "exit code $rc; log: $WORK/log.txt; results: $WORK/out"
exit "$rc"
