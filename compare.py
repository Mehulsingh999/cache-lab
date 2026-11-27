"""Run all 10 questions in each mode and print a table for the post.

  python compare.py              # shows the estimated cost and asks before spending anything
  python compare.py --yes        # skip the question
  python compare.py --modes cache broken

Runs one call at a time on purpose: a cache entry is only readable after the first call has started answering.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modes", nargs="+", default=lab.MODES, choices=lab.MODES)
    ap.add_argument("--yes", action="store_true")
    args = ap.parse_args()

    client = lab.get_client()
    qs = lab.questions()
    tokens = lab.estimate_tokens(client)
    est = lab.estimate_cost(tokens, len(qs), args.modes)
    print(f"Handbook prompt: {tokens:,} tokens. {len(qs)} questions x {len(args.modes)} modes.")
    print("Estimated worst-case cost:", ", ".join(f"{m} ${c:.2f}" for m, c in est.items()),
          f"| total ${sum(est.values()):.2f}")
    if not args.yes and input("Run it? [y/N] ").strip().lower() != "y":
        sys.exit("Cancelled. Nothing was spent.")

    doc = lab.handbook()
    results = {}
    for mode in args.modes:
        rows = []
        print(f"\n== {mode} ==")
        for i, q in enumerate(qs, 1):
            try:
                r = lab.ask(client, mode, q["q"], doc)
            except Exception as e:
                sys.exit(f"Stopped on {mode} question {i}: {type(e).__name__}: {e}\nRun python diagnose.py")
            r["correct"] = lab.is_correct(r["answer"], q["answer"])
            u = r["usage"]
            print(f"  q{i:<2} {'ok   ' if r['correct'] else 'WRONG'} write={u['cache_write']:>6} read={u['cache_read']:>6} "
                  f"full-price={u['input']:>6}  first token {r['ttft']:.2f}s  ${r['cost']:.4f}")
            rows.append(r)
        results[mode] = rows

    out = pathlib.Path("results")
    out.mkdir(exist_ok=True)
    (out / "run.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    print("\n| Mode | Correct | Cache reads | Cost for 10 questions | Cost per 1,000 | Avg first token (s) | First token after q1 (s) |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for mode, rows in results.items():
        c = sum(r["cost"] for r in rows)
        hits = sum(1 for r in rows if r["usage"]["cache_read"] > 0)
        later = rows[1:] or rows
        print(f"| {mode} | {sum(r['correct'] for r in rows)}/{len(rows)} | {hits}/{len(rows)} | ${c:.3f} | "
              f"${c / len(rows) * 1000:,.2f} | {sum(r['ttft'] for r in rows) / len(rows):.2f} | "
              f"{sum(r['ttft'] for r in later) / len(later):.2f} |")
    if "no_cache" in results and "cache" in results:
        a = sum(r["cost"] for r in results["no_cache"])
        b = sum(r["cost"] for r in results["cache"])
        print(f"\nCaching cut the bill by {(1 - b / a):.0%} ({a / b:.1f}x cheaper).")
    if "broken" in results and "no_cache" in results:
        a = sum(r["cost"] for r in results["no_cache"])
        b = sum(r["cost"] for r in results["broken"])
        print(f"The timestamp bug cost {(b / a - 1):+.0%} vs. no caching at all.")


if __name__ == "__main__":
    main()
