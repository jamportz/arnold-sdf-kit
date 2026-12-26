#!/bin/bash
# build.sh RECIPE...: compiles recipes/RECIPE/node.cpp against the Arnold in $ARNOLD_ROOT, into recipes/RECIPE/built/RECIPE.so
set -e; HERE=$(cd "$(dirname "$0")/.." && pwd); [ -f "$ARNOLD_ROOT/include/ai.h" ] || [ -f "$ARNOLD_ROOT/include/arnold/ai.h" ] || { echo "Set ARNOLD_ROOT to the folder that holds Arnold's bin/ and include/"; exit 1; }
CXX=${CXX:-$(command -v x86_64-conda-linux-gnu-g++ || command -v g++)}
for R in "$@"; do
  D=$HERE/recipes/$R; [ -f "$D/node.cpp" ] || D=$(cd "$R" && pwd); mkdir -p "$D/built"
  "$CXX" -std=c++17 -O3 -march=x86-64-v3 -ffast-math -fPIC -shared -I"$ARNOLD_ROOT/include" -I"$ARNOLD_ROOT/include/arnold" -o "$D/built/$(basename "$D").so" "$D/node.cpp" -L"$ARNOLD_ROOT/bin" -lai -lpthread
  echo "built $D/built/$(basename "$D").so"
done
