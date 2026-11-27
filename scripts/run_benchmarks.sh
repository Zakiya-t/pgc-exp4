#!/usr/bin/env bash
# Rebuild and execute the lab programs. Run from any directory.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
mkdir -p build

command -v gcc >/dev/null || { echo "gcc is required" >&2; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required" >&2; exit 1; }

gcc -O2 src/false_sharing.c -fopenmp -o build/false_sharing
gcc -O2 src/numa_sweep.c -fopenmp -o build/numa_sweep
gcc -O2 src/compare_numa.c -fopenmp -o build/compare_numa

printf '\n=== Coherence simulator ===\n'
python3 src/coherence_sim.py 1000
printf '\n=== False sharing: 2 threads ===\n'
OMP_NUM_THREADS=2 ./build/false_sharing adjacent
OMP_NUM_THREADS=2 ./build/false_sharing padded
printf '\n=== NUMA topology ===\n'
numactl --hardware
printf '\n=== NUMA sweep: normal policy ===\n'
OMP_NUM_THREADS=2 ./build/numa_sweep 512
OMP_NUM_THREADS=1 ./build/numa_sweep 512
printf '\n=== NUMA sweep: node 0 CPU and memory binding ===\n'
OMP_NUM_THREADS=2 numactl --cpunodebind=0 --membind=0 ./build/numa_sweep 512
printf '\n=== Integrated comparison ===\n'
./build/compare_numa
