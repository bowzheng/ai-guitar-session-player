#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -c 'import numpy'
mkdir -p raw Audio
clang++ -std=c++20 -O3 -Icppgrm render.cpp -o render
python3 score.py | ./render
python3 pack.py
