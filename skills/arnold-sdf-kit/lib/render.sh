#!/bin/bash
# render.sh RECIPE [SCENE] [more for kick]: renders recipes/RECIPE/SCENE.usda (scene.usda if none is named), says what the log warned of, and develops a JPEG
set -e; LIB=$(cd "$(dirname "$0")" && pwd); D=$LIB/../recipes/$1; [ -d "$D" ] || D=$1; D=$(cd "$D" && pwd); shift; S=scene; if [ -n "$1" ] && [ "${1#-}" = "$1" ]; then S=$1; shift; fi
mkdir -p "$D/out"; cd "$D/out"; rm -f ./*.exr.part; LOG=$S.log; BEFORE=$(date +%s); R=0
"$ARNOLD_ROOT/bin/kick" -i "$D/$S.usda" -l "$D/built" -dw -dp -nstdin -v 4 -logfile "$LOG" "$@" > /dev/null || R=$?
grep -E "ERROR|WARNING|\[kit\]" "$LOG" | cut -c1-220 | sort -u -k3 | head -40 || true
echo "kick ended with code $R after $(($(date +%s) - BEFORE)) s"
for E in $(find . -maxdepth 1 -name '*.exr' -newermt "@$((BEFORE - 1))"); do
  python3 "$LIB/develop.py" "$E" "${E%.exr}.jpg" && echo "look at $D/out/$(basename "${E%.exr}").jpg" || echo "not developed (pip install -r requirements.txt): $D/out/$(basename "$E")"
done
exit $R
