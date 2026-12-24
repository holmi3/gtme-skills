#!/usr/bin/env python3
"""log_run.py: add one run of the model to the score history. Standard library only.

    python log_run.py --model model.json --file accounts.csv --runs runs.jsonl --label "v2, size ceiling added" \
                      --note "Big consumer contact centers scored like strong fits, so fit now stops at 300 agents." \
                      [--as-of YYYY-MM-DD] [--at 2026-01-15T10:40] [--agree 80]

It scores every row of the file with the model in memory, counts the bands, and appends one line to runs.jsonl:
the label, the time, the model's name, the band counts and a plain note on what changed and why. Nothing else on
disk changes. render_page.py --runs runs.jsonl shows the history as a timeline, newest first, one stacked band bar
per run. Log a run each time the model or the data changes (stage 4 iterations, a data refresh, a hand-check fix),
so anyone can see what moved and why. --agree is the share of hand-checked accounts the person marked as the right
band (stage 7); leave it out until a hand check has been done.
"""
import argparse, datetime as dt, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from score import read, score_row  # noqa: E402

BANDS = ["hot", "warm", "cold", "research", "out"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True); ap.add_argument("--file", required=True); ap.add_argument("--runs", required=True)
    ap.add_argument("--label", help="short name for the run; default: the model's name")
    ap.add_argument("--note", required=True, help="plain words: what changed and why, and what it did")
    ap.add_argument("--as-of", help="the date the scoring uses for recency (score.py --as-of); default: today")
    ap.add_argument("--at", help="when the run happened, ISO date or date-time; default: now")
    ap.add_argument("--agree", type=float, help="percent of hand-checked accounts marked right band (stage 7)")
    a = ap.parse_args()
    model = json.loads(Path(a.model).read_text(encoding="utf-8-sig"))
    rows, _ = read(a.file)
    day = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    counts = {b: 0 for b in BANDS}
    for r in rows:
        b = score_row(r, model, day)["band"]
        counts[b] = counts.get(b, 0) + 1
    entry = {"label": (a.label or model.get("name") or "run").strip(), "at": a.at or dt.datetime.now().isoformat(timespec="minutes"),
             "model": model.get("name", ""), "rows": len(rows), "counts": counts, "note": " ".join(a.note.split())}
    if a.agree is not None:
        entry["agree"] = round(a.agree)
    with open(a.runs, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"logged '{entry['label']}' to {a.runs}: " + ", ".join(f"{k} {v}" for k, v in counts.items()))


if __name__ == "__main__":
    main()
