#!/bin/sh
set -eu
cd "$(dirname "$0")"
clang++ -O3 -std=c++20 -I../phase0 -I../phase0/cppgrm engine.cpp -o engine
