#!/usr/bin/env bash
# Runs every pre-registered FX study (grids/fx/*.json) through the factory, resumable.
cd "$(dirname "$0")/.." || exit 1
for f in grids/fx/*.json; do
  n=$(basename "$f" .json)
  [ -f "results/registry_fx/$n.csv" ] && continue
  echo "=== $n $(date +%H:%M:%S)"
  python tools/factory.py --study "$f" --workers 9 --registry results/registry_fx 2>&1 | grep -v "WARNING: daily_loss_limit"
done
echo "=== ALL DONE $(date +%H:%M:%S)"
