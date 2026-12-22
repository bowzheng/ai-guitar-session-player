#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
clang++ -std=c++20 -O3 -I../phase0 -I../phase0/cppgrm host.cpp -o "$1"
