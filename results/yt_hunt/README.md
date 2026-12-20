# YouTube strategy hunt

Goal (user, 2026-11-26): find the best trading or investing strategy on YouTube, of ANY style (scalping,
day trading, swing, trend, monthly investing, investing in general), from ANY channel (popularity ignored, small
channels on purpose), test each unique rule once with the usual standard, and show every video (link + channel)
in the tracker: https://claude.ai/artifact/99XTE9udn3QdMNkQWTiZjT

## Pipeline
1. **Search** `python tools/yt_hunt.py search [--mode both|relevance|deep]` over `queries.txt` (136 terms), then
   `queries2.txt`, `queries3.txt` and `queries4.txt` (round 4, 2026-11-26: 77 terms, registry 12,001 -> 19,435).
   relevance = top 30 per term; deep = top 80 + "<term> 2026" + "<term> 2025" (reaches small and new channels;
   YouTube ignores an upload-date sort for this kind of request). Every video lands once in `data/yt/registry.csv`.
2. **Triage** `python tools/yt_triage.py` scores titles for a testable rule (backtest / rules / tested ...) vs
   noise (live, news, predictions, shorts). Views are NOT used. Pick each batch across styles and channel sizes.
3. **Transcribe** `python tools/yt_hunt.py transcribe ID ... --model medium.en --workers 2`: audio only
   (yt-dlp, temporary folder, deleted after), Whisper medium.en (captions are not used: inaccurate),
   non-English skipped. Transcripts: `videos/yt/<id>.txt` (title, channel, url in the header).
4. **Extract + dedupe**: exact rules with quotes and timestamps; a rule already tested (any earlier round or
   earlier video) is marked Duplicate and linked to that result instead of re-testing.
5. **Test**: pre-registered plan per batch (`results/yt_hunt/batchN_PLAN.md`), real XM Standard costs, the 11-market
   standard universe, sessions, coin baseline, both halves, luck score, hidden final exam; investing rules on
   yearly return / drop vs buy-and-hold.
6. **Tracker**: one record per analysed video in the artifact database (`videos/<youtube id>`), `meta/summary`.
   Seed records: `tools/yt_tracker_seed.py` (videos tested before the hunt).

## Rules for accuracy
- Never re-test a rule family already tested; link instead.
- A pass needs the usual bar (t >= 3 counted per day/event where trades overlap, most markets, both halves,
  beats coin, final exam). "Watch" = promising but unproven.
- Registry saves merge with disk (several jobs may run at once).
- User chose automatic batches (no approval per batch), XM Standard costs (switch to Ultra Low when the user has
  an Ultra Low demo to record spreads), audio + price-data downloads approved.
