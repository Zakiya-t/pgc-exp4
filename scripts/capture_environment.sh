#!/usr/bin/env bash
# Capture version/topology details for reproducibility. Does not run benchmarks.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/results/environment.txt"
{
  echo "Captured at: $(date --iso-8601=seconds)"
  echo
  echo "=== OS ==="
  (grep -E '^(PRETTY_NAME|VERSION_ID)=' /etc/os-release || true)
  echo
  echo "=== Kernel ==="
  uname -a
  echo
  echo "=== CPU topology ==="
  lscpu | grep -E '^(Model name|CPU\(s\)|Thread\(s\) per core|Core\(s\) per socket|Socket\(s\)|NUMA node\(s\)|NUMA node[0-9]+ CPU\(s\))' || true
  echo
  echo "=== NUMA hardware ==="
  if command -v numactl >/dev/null 2>&1; then numactl --hardware; else echo "numactl not installed"; fi
  echo
  echo "=== Tool versions ==="
  gcc --version | head -n 1 || true
  python3 --version || true
  if command -v numactl >/dev/null 2>&1; then numactl --version; fi
} > "$OUT"
echo "Environment details written to $OUT"
