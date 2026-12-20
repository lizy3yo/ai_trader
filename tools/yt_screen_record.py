"""Collect the transcript-screen verdicts (results/yt_hunt/screen/s*.json, written by read-only helper agents from
results/yt_hunt/EXTRACT_PROMPT.md) into tracker documents and registry statuses.

  python tools/yt_screen_record.py        -> results/yt_hunt/seed_screen/<id>.json (duplicate / not testable / not a strategy)
                                             results/yt_hunt/new_rules.json (verdict 'new': queued for a test batch)

Videos marked 'new' are NOT written to the tracker here: their record comes from the test batch that tests them.
"""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.yt_hunt as H      # noqa: E402

VERD = {"duplicate": ("Duplicate", "duplicate"), "not_testable": ("Not testable", "not_testable"),
        "not_strategy": ("Not testable", "not_strategy")}


def main() -> None:
    reg = H.load_reg()
    out = ROOT / "results/yt_hunt/seed_screen"
    out.mkdir(parents=True, exist_ok=True)
    newq_p = ROOT / "results/yt_hunt/new_rules.json"
    newq = json.loads(newq_p.read_text(encoding="utf-8")) if newq_p.exists() else {}
    n = {"Duplicate": 0, "Not testable": 0, "new": 0}
    tested = {Path(p).stem for p in glob.glob(str(ROOT / "results/yt_hunt/seed_b[0-9]*/*.json"))}   # a test batch wins
    for f in sorted(glob.glob(str(ROOT / "results/yt_hunt/screen/s*.json"))):
        for v in json.loads(Path(f).read_text(encoding="utf-8")):
            vid = v["id"]
            r = reg.get(vid)
            if r is None or vid in tested:
                (out / f"{vid}.json").unlink(missing_ok=True)
                continue
            if v["verdict"] == "new":
                if vid not in newq:
                    newq[vid] = {**v, "title": r["title"], "channel": r["channel"], "screen_file": Path(f).name, "tested": False}
                n["new"] += 1
                continue
            verdict, status = VERD.get(v["verdict"], ("Not testable", "not_testable"))
            note = v.get("note", "")
            if v.get("own_test"):
                note = f"{note} | Video's own test: {v['own_test']}"
            if v["verdict"] == "not_strategy":
                note = f"No trading rule (tutorial / commentary). {note}"
            doc = {"title": r["title"], "url": r["url"], "channel": r["channel"], "channel_url": r.get("channel_url", ""),
                   "views": int(float(r["views"])) if r.get("views") else None,
                   "subs": int(float(r["subs"])) if r.get("subs") else None, "uploaded": r.get("upload_date", ""),
                   "style": v.get("style", ""), "claim": v.get("claim", ""), "rule": v.get("rule", ""),
                   "family": v.get("family", ""), "verdict": verdict, "round": ("Hunt screen (round 10)" if int(Path(f).stem[1:]) >= 75 else "Hunt screen (round 9)" if int(Path(f).stem[1:]) >= 72 else "Hunt screen (round 8)" if int(Path(f).stem[1:]) >= 67 else "Hunt screen (round 7)" if int(Path(f).stem[1:]) >= 63 else "Hunt screen (round 6)" if int(Path(f).stem[1:]) >= 61 else "Hunt screen (round 5)" if int(Path(f).stem[1:]) >= 56 else "Hunt screen (round 4)"), "note": note}
            doc = {k: x for k, x in doc.items() if x not in (None, "")}
            (out / f"{vid}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
            r.update(status=status, verdict=verdict, family=v.get("family", ""), round="Hunt screen", note=note[:200])
            n[verdict] += 1
    H.save_reg(reg)
    newq_p.write_text(json.dumps(newq, indent=1, ensure_ascii=False), encoding="utf-8")
    pending = [k for k, x in newq.items() if not x.get("tested")]
    print(f"screened: {n}; new rules queued (not yet tested): {len(pending)}")
    for k in pending:
        print(f"  {k}: {newq[k].get('family', '')} | {newq[k].get('market_tf', '')}")


if __name__ == "__main__":
    main()
