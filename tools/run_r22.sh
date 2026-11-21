#!/bin/bash
# Round 22: candle-pattern factory studies, then the exact-rule video test.
cd "$(dirname "$0")/.."
for f in grids/r22/*.json; do n=$(basename "$f" .json)
  [ -f "results/registry_r22/$n.csv" ] && continue
  echo "=== $n $(date +%H:%M:%S)"
  python tools/factory.py --study "$f" --workers 9 --registry results/registry_r22 2>&1 | grep -v "WARNING: daily_loss_limit" | grep -E "FINALISTS|configurations|Error|Traceback"
done
echo "=== FACTORY DONE $(date +%H:%M:%S)"
python tools/video_r22_test.py 2>&1
echo "=== ALL DONE $(date +%H:%M:%S)"
