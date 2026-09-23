#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ ! -f emllang.cpp ]]; then
  echo "error: emllang.cpp not found (run this from the submission root)" >&2
  exit 1
fi

CXX=${CXX:-g++}
"$CXX" -O2 -std=c++20 emllang.cpp -o emllang

TMP=$(mktemp -d)
trap 'rm -rf "$TMP" emllang' EXIT

# Count 1..100
seq 1 100 > "$TMP/count100.expected"
./emllang examples/count100/count100.eml > "$TMP/count100.out"
diff -u "$TMP/count100.expected" "$TMP/count100.out"

# 8 queens
printf '92.000000\n' > "$TMP/queens.expected"
./emllang examples/8queens/8queens.eml > "$TMP/queens.out"
diff -u "$TMP/queens.expected" "$TMP/queens.out"

# Brainfuck interpreter
./emllang examples/bf/bf.eml < examples/bf/hello.bf > "$TMP/bf.out"
printf 'Hello world!\n' > "$TMP/bf.expected"
diff -u "$TMP/bf.expected" "$TMP/bf.out"

# Runtime-input Sudoku
./emllang examples/sudoku/sudoku.eml \
  < examples/sudoku/puzzle.txt > "$TMP/sudoku.out"
diff -u examples/sudoku/solution.txt "$TMP/sudoku.out"

# 100 digits of pi
./emllang examples/pi100/pi100.eml > "$TMP/pi100.out"
diff -u examples/pi100/expected.txt "$TMP/pi100.out"

# Runtime-input Mandelbrot: both inputs should produce a 48x24 image,
# and changing the viewport should change the image.
./emllang examples/mandelbrot/mandelbrot.eml \
  < examples/mandelbrot/viewport.txt > "$TMP/mandelbrot.out"
./emllang examples/mandelbrot/mandelbrot.eml \
  < examples/mandelbrot/zoom.txt > "$TMP/mandelbrot_zoom.out"
[[ $(wc -l < "$TMP/mandelbrot.out") -eq 24 ]]
[[ $(wc -l < "$TMP/mandelbrot_zoom.out") -eq 24 ]]
! cmp -s "$TMP/mandelbrot.out" "$TMP/mandelbrot_zoom.out"

# Generator syntax sanity.
python3 -m py_compile examples/*/generate.py

# Also smoke-test the reference interpreter if it is included.
if [[ -f emllang.py ]]; then
  python3 emllang.py examples/count100/count100.eml > "$TMP/count100.py.out"
  diff -u "$TMP/count100.expected" "$TMP/count100.py.out"
fi

echo "OK"
