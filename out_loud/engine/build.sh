#!/bin/sh
cd "$(dirname "$0")" && g++ -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp -shared -fPIC -std=c++17 -o hanji.so hanji.cpp && echo built
