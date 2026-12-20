"""YouTube strategy hunt (2026-11-26). Finds trading / investing strategy videos on YouTube, keeps a registry
of every video seen (no duplicates), and makes accurate transcripts from the AUDIO (Whisper), not captions.

Registry: data/yt/registry.csv (one row per video id). Transcripts: videos/yt/<id>.txt.
Audio is downloaded to a temporary folder and deleted right after transcription.

  python tools/yt_hunt.py search  [--per 30] [--queries results/yt_hunt/queries.txt]
  python tools/yt_hunt.py transcribe ID [ID ...] [--model medium.en] [--workers 2] [--force]
  python tools/yt_hunt.py status
  python tools/yt_hunt.py lookup "exact title"         (find a video by title; used for the backfill)
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "data/yt/registry.csv"
TXT = ROOT / "videos/yt"
FIELDS = ["id", "url", "title", "channel", "channel_url", "views", "subs", "duration", "upload_date", "query", "found",
          "status", "family", "verdict", "round", "note"]
# status: new -> transcribed -> triaged (family set) -> tested | duplicate | not_testable | not_english | skipped


def load_reg() -> dict:
    if not REG.exists():
        return {}
    with REG.open(encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def save_reg(reg: dict) -> None:
    """Merge-save: rows already on disk that this process does not hold are kept (several jobs may run
    at once); rows this process holds win."""
    REG.parent.mkdir(parents=True, exist_ok=True)
    disk = load_reg()
    disk.update(reg)
    reg.clear()
    reg.update(disk)
    tmp = REG.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in reg.values():
            w.writerow({k: r.get(k, "") for k in FIELDS})
    for k in range(20):                     # Windows can lock the file for a moment (indexer / antivirus)
        try:
            tmp.replace(REG)
            break
        except PermissionError:
            if k == 19:
                raise
            time.sleep(0.5)


def ydl(extra=None):
    import yt_dlp
    o = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True}
    o.update(extra or {})
    return yt_dlp.YoutubeDL(o)


def search(args) -> None:
    reg = load_reg()
    qs = [q.strip() for q in Path(args.queries).read_text(encoding="utf-8").splitlines() if q.strip() and not q.startswith("#")]
    new = 0
    with ydl() as y:
        for q in qs:
            # relevance = top results; deep = further down the ranking + recent-year variants, which is where
            # small and new channels sit (YouTube ignores an upload-date sort for this kind of request)
            jobs = []
            if args.mode in ("both", "relevance"):
                jobs.append((q, args.per))
            if args.mode in ("both", "deep"):
                jobs += [(q, 80), (q + " 2026", 40), (q + " 2025", 40)]
            for qq, nper in jobs:
                mode = qq
                try:
                    r = y.extract_info(f"ytsearch{nper}:{qq}", download=False)
                except Exception as e:                              # one failed query must not stop the sweep
                    print(f"  ! {mode}: {e}", flush=True)
                    continue
                for e in r.get("entries") or []:
                    vid = e.get("id")
                    if not vid or vid in reg:
                        continue
                    dur = e.get("duration") or 0
                    status = "new"
                    if dur and (dur < 150 or dur > 5400):            # shorts / multi-hour streams
                        status = "skipped"
                    reg[vid] = {"id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "title": e.get("title", ""),
                                "channel": e.get("channel") or e.get("uploader") or "",
                                "channel_url": e.get("channel_url") or e.get("uploader_url") or "",
                                "views": e.get("view_count") or "", "duration": dur, "query": q,
                                "found": time.strftime("%Y-%m-%d"), "status": status,
                                "note": "short or very long video" if status == "skipped" else ""}
                    new += 1
            print(f"  {q}: registry {len(reg)}", flush=True)
            save_reg(reg)
    print(f"search done: {new} new videos, registry {len(reg)}")


def _transcribe_one(vid: str, model_name: str, threads: int, beam: int = 5) -> tuple:
    import yt_dlp
    from faster_whisper import WhisperModel
    tmp = Path(tempfile.mkdtemp(prefix="ythunt_"))                  # isolated folder for the untrusted download
    try:
        o = {"quiet": True, "no_warnings": True, "format": "bestaudio[ext=m4a]/bestaudio",
             "outtmpl": str(tmp / "%(id)s.%(ext)s"), "noplaylist": True}
        with yt_dlp.YoutubeDL(o) as y:
            info = y.extract_info(f"https://www.youtube.com/watch?v={vid}", download=True)
        files = list(tmp.iterdir())
        if not files:
            return vid, "error", "no audio", info
        m = WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=threads)
        segs, ti = m.transcribe(str(files[0]), vad_filter=True, beam_size=beam)
        if ti.language != "en" or ti.language_probability < 0.5:
            return vid, "not_english", f"{ti.language} {ti.language_probability:.2f}", info
        lines = [f"[{int(s.start) // 60:02d}:{int(s.start) % 60:02d}] {s.text.strip()}" for s in segs]
        TXT.mkdir(parents=True, exist_ok=True)
        head = (f"# {info.get('title', '')}\n# channel: {info.get('channel', '')} ({info.get('channel_url', '')})\n"
                f"# url: https://www.youtube.com/watch?v={vid}\n# uploaded: {info.get('upload_date', '')} | views: "
                f"{info.get('view_count', '')} | duration {ti.duration / 60:.1f} min | model {model_name} beam {beam}\n\n")
        (TXT / f"{vid}.txt").write_text(head + "\n".join(lines), encoding="utf-8")
        return vid, "transcribed", "", info
    except Exception as e:
        return vid, "error", str(e)[:200], {}
    finally:
        for f in tmp.iterdir():
            f.unlink(missing_ok=True)
        tmp.rmdir()


def transcribe(args) -> None:
    reg = load_reg()
    ids = [i for i in args.ids if args.force or not (TXT / f"{i}.txt").exists()]
    threads = max(1, (os.cpu_count() or 4) // args.workers)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for vid, st, note, info in ex.map(_transcribe_one, ids, [args.model] * len(ids), [threads] * len(ids), [args.beam] * len(ids)):
            r = reg.setdefault(vid, {"id": vid, "url": f"https://www.youtube.com/watch?v={vid}"})
            r["status"], r["note"] = st, note
            if info:
                r["title"] = info.get("title", r.get("title", ""))
                r["channel"] = info.get("channel", r.get("channel", ""))
                r["channel_url"] = info.get("channel_url", r.get("channel_url", ""))
                r["views"] = info.get("view_count", r.get("views", ""))
                r["subs"] = info.get("channel_follower_count", "")
                r["upload_date"] = info.get("upload_date", "")
                r["duration"] = info.get("duration", r.get("duration", ""))
            save_reg(reg)
            print(f"  {vid}: {st} {note}", flush=True)


def status(_args) -> None:
    from collections import Counter
    reg = load_reg()
    print(f"{len(reg)} videos in the registry")
    for k, v in Counter(r["status"] for r in reg.values()).most_common():
        print(f"  {k:14s} {v}")


def lookup(args) -> None:
    with ydl() as y:
        r = y.extract_info(f"ytsearch5:{args.title}", download=False)
    for e in r.get("entries") or []:
        print(e.get("id"), "|", e.get("title"), "|", e.get("channel"), "|", e.get("view_count"))


def main() -> None:
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("search")
    s.add_argument("--per", type=int, default=30)
    s.add_argument("--queries", default=str(ROOT / "results/yt_hunt/queries.txt"))
    s.add_argument("--mode", choices=["both", "relevance", "deep"], default="both")
    t = sp.add_parser("transcribe")
    t.add_argument("ids", nargs="+")
    t.add_argument("--model", default="medium.en")
    t.add_argument("--workers", type=int, default=2)
    t.add_argument("--beam", type=int, default=5, help="1 = greedy, ~2x faster (screening pass)")
    t.add_argument("--force", action="store_true", help="re-transcribe even if a transcript exists (e.g. medium.en over a small.en screening copy)")
    sp.add_parser("status")
    lk = sp.add_parser("lookup")
    lk.add_argument("title")
    a = p.parse_args()
    {"search": search, "transcribe": transcribe, "status": status, "lookup": lookup}[a.cmd](a)


if __name__ == "__main__":
    main()
