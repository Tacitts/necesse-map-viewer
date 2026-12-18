#!/bin/bash
# Compare the viewer with the game over a set of test areas.
#   NECESSE_JAR=/path/to/Necesse.jar bash sweep.sh [seed] [out folder]
# Builds reference dumps with the game's own generator (LDump, cached in the out folder),
# then runs compare.js on each and prints the match per area.
# Set AREAS="level:x:y ..." to choose other 128x128 areas, or ALL_BIOMES=1 to include 5 extra areas covering every biome on every layer (for LS9oW).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
SEED="${1:-LS9oW}"
OUT="${2:-$HERE/out}"
mkdir -p "$OUT/classes"
: "${NECESSE_JAR:?set NECESSE_JAR to the path of Necesse.jar}"
if [ ! -f "$OUT/classes/LDump.class" ]; then
  javac --release 17 -nowarn -d "$OUT/classes" -cp "$NECESSE_JAR" "$HERE"/../java/*.java
fi
DEFAULT_AREAS="surface:448:128 surface:232:248 surface:40:700 surface:-600:500 surface:1200:-900 cave:232:248 cave:-900:300 cave:700:-1200 deepcave:232:248 deepcave:-700:-500 deepcave:900:900"
if [ -n "$ALL_BIOMES" ]; then
  DEFAULT_AREAS="$DEFAULT_AREAS surface:-100:-340 surface:180:-300 cave:-100:-340 cave:-310:180 deepcave:70:-120"
fi
AREAS="${AREAS:-$DEFAULT_AREAS}"
for a in $AREAS; do
  IFS=: read L X Y <<< "$a"
  REF="$OUT/${SEED}_${L}_${X}_${Y}.txt"
  if [ ! -s "$REF" ]; then
    (cd "$OUT" && java -cp "classes:$NECESSE_JAR" LDump "$SEED" "$L" "$X" "$Y" 128 128 "$REF" > /dev/null 2>&1)
  fi
  printf '%-22s ' "$L $X $Y"
  VIEWER=1 N=0 node "$HERE/compare.js" "$SEED" "$L" "$X" "$Y" 128 128 "$REF" | head -2 | tr '\n' ' '
  echo
done
