#!/usr/bin/env bash
# List pool videos that have a transcript but were not yet sent to a screening helper; mark them dispatched.
cd "$(dirname "$0")/.."
for i in $(cat ${POOL:-results/yt_hunt/pool_ids.txt}); do [ -f "videos/yt/$i.txt" ] && ! grep -qx -- "$i" results/yt_hunt/screen/dispatched.txt && echo "$i"; done > results/yt_hunt/screen/ready.txt
cat results/yt_hunt/screen/ready.txt >> results/yt_hunt/screen/dispatched.txt
echo "ready: $(wc -l < results/yt_hunt/screen/ready.txt) | transcripts on disk: $(for i in $(cat ${POOL:-results/yt_hunt/pool_ids.txt}); do [ -f videos/yt/$i.txt ] && echo x; done | wc -l) of $(wc -l < ${POOL:-results/yt_hunt/pool_ids.txt})"
tr '\n' ' ' < results/yt_hunt/screen/ready.txt; echo
