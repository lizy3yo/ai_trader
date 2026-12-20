"""Find the YouTube link + channel of every video tested before the hunt (videos/*.txt, rounds up to 25) by
exact-title search, and mark them in data/yt/registry.csv as already tested (so they are never re-done).

  python tools/yt_backfill.py      -> results/yt_hunt/backfill.csv
"""
from __future__ import annotations

import csv
import datetime as dt
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

ROUNDS = [(dt.date(2026, 11, 23), "R25"), (dt.date(2026, 11, 22), "R24"), (dt.date(2026, 11, 20), "R23"),
          (dt.date(2026, 11, 16), "R22"), (dt.date(2026, 11, 13), "R21")]


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", s.lower().replace("’", "").replace("'", "")).strip()


def round_of(p: Path) -> str:
    d = dt.date.fromtimestamp(p.stat().st_mtime)
    for start, lab in ROUNDS:
        if d >= start:
            return lab
    return "R1-R20"


def main() -> None:
    reg = H.load_reg()
    rows = []
    with H.ydl() as y:
        for p in sorted((ROOT / "videos").glob("*.txt")):
            title = p.stem
            try:
                r = y.extract_info(f"ytsearch5:{title}", download=False)
                ents = r.get("entries") or []
            except Exception as e:
                ents = []
                print("  !", title, e)
            best, score = None, 0.0
            for e in ents:
                sc = SequenceMatcher(None, norm(title), norm(e.get("title", ""))).ratio()
                if sc > score:
                    best, score = e, sc
            ok = best is not None and score >= 0.85
            rnd = round_of(p)
            row = {"file": p.name, "round": rnd, "match": f"{score:.2f}", "id": best.get("id") if ok else "",
                   "title": best.get("title") if ok else title, "channel": best.get("channel", "") if ok else "",
                   "views": best.get("view_count", "") if ok else ""}
            rows.append(row)
            if ok:
                vid = best["id"]
                reg[vid] = {**reg.get(vid, {}), "id": vid, "url": f"https://www.youtube.com/watch?v={vid}",
                            "title": best.get("title", ""), "channel": best.get("channel", ""),
                            "channel_url": best.get("channel_url", ""), "views": best.get("view_count", ""),
                            "duration": best.get("duration", ""), "status": "tested", "round": rnd,
                            "verdict": "Fail", "query": "backfill (sent by user)", "found": "2026-11-26"}
            print(f"  [{rnd}] {score:.2f} {title[:60]} -> {row['channel']}", flush=True)
    H.save_reg(reg)
    out = ROOT / "results/yt_hunt/backfill.csv"
    with out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"matched {sum(1 for r in rows if r['id'])} of {len(rows)}")


if __name__ == "__main__":
    main()
