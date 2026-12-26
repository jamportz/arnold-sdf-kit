#!/bin/bash
# build.sh: compiles the simulations, and the plug-ins too if ARNOLD_ROOT is set. Everything goes into built/
set -e; cd "$(dirname "$0")"; mkdir -p built
CC=${CC:-$(command -v x86_64-conda-linux-gnu-gcc || command -v gcc)}; CXX=${CXX:-$(command -v x86_64-conda-linux-gnu-g++ || command -v g++)}
C="-O3 -march=native -ffast-math -fopenmp"
for L in balloon/flip balloon/photon coffee/milk rain-cloud/cloud velcro/rods; do "$CC" $C -shared -fPIC -o $L.so $L.c -lm; echo "built $L.so"; done
for P in ice/melt ice/puddle; do "$CC" $C -o $P $P.c -lm; echo "built $P"; done
[ -f "$ARNOLD_ROOT/include/ai.h" ] || [ -f "$ARNOLD_ROOT/include/arnold/ai.h" ] || { echo "ARNOLD_ROOT isn't set, so the Arnold plug-ins were left out"; exit 0; }
for P in wt wtvol; do
  "$CXX" -std=c++17 -O3 -march=x86-64-v3 -ffast-math -fPIC -shared -I"$ARNOLD_ROOT/include" -I"$ARNOLD_ROOT/include/arnold" -o built/$P.so plugin/$P.cpp -L"$ARNOLD_ROOT/bin" -lai
  echo "built built/$P.so"
done
