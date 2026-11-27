#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <folder-containing-existing-experiment-sources>" >&2
  echo "Example: $0 ~/Desktop/pgclab/exp4" >&2
  exit 2
fi

source_dir="$(realpath "$1")"
repo_root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$repo_root/src"

files=(coherence_sim.py false_sharing.c numa_sweep.c compare_numa.c)
missing=0
for file in "${files[@]}"; do
  if [[ -f "$source_dir/$file" ]]; then
    cp "$source_dir/$file" "$repo_root/src/$file"
    echo "Imported: $file"
  else
    echo "Missing: $source_dir/$file" >&2
    missing=1
  fi
done

if [[ "$missing" -ne 0 ]]; then
  echo "One or more source files were not found. Check the filenames and source directory." >&2
  exit 1
fi

echo "All four source files imported into: $repo_root/src"
