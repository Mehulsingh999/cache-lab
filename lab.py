"""Cache Lab: the same handbook questions, sent three ways.

  no_cache   the whole handbook is billed at full price on every question
  cache      the handbook is marked with cache_control: the first call writes it, the rest read it at 10% price
  broken     same as cache, but a timestamp sits BEFORE the handbook (a very common pattern).
             The prefix changes every call, so the cache is rewritten every time and never read.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import time

from dotenv import load_dotenv

load_dotenv()
DATA = pathlib.Path(__file__).parent / "sample_data"
MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

# $ per 1M tokens (Claude Sonnet 4.x list prices). Cache write = 1.25x input, cache read = 0.1x input.
PRICE = {"input": 3.00, "cache_write": 3.75, "cache_read": 0.30, "output": 15.00}

INSTRUCTIONS = ("You answer store staff questions using only the handbook below. "
                 "Apply the standard policy unless the question names a store. Be brief.\n\n")
FORMAT = "\n\nFinish with one last line: ANSWER: followed by the number only, no units or words."
MODES = ["no_cache", "cache", "broken"]


def handbook() -> str:
    return (DATA / "handbook.md").read_text(encoding="utf-8")


def questions() -> list[dict]:
    return json.loads((DATA / "questions.json").read_text(encoding="utf-8"))


def get_client():
    import anthropic
    key = (os.getenv("ANTHROPIC_API_KEY") or "").strip().strip('"').strip("'").strip()
    return anthropic.Anthropic(api_key=key or None, max_retries=3, timeout=120)


def system_blocks(mode: str, doc: str, now: str | None = None) -> list[dict]:
    """What goes before the question. Caching works on the exact prefix: any change before the
    cache_control marker means a different prefix, so nothing can be reused."""
    hb = {"type": "text", "text": "HANDBOOK\n\n" + doc}
    if mode == "no_cache":
        return [{"type": "text", "text": INSTRUCTIONS}, hb]
    hb["cache_control"] = {"type": "ephemeral"}
    if mode == "cache":
        return [{"type": "text", "text": INSTRUCTIONS}, hb]
    if mode == "broken":
        now = now or dt.datetime.now().isoformat(timespec="microseconds")
        return [{"type": "text", "text": f"Current time: {now}\n{INSTRUCTIONS}"}, hb]
    raise ValueError(mode)


def cost(u: dict) -> float:
    return (u["input"] * PRICE["input"] + u["cache_write"] * PRICE["cache_write"]
            + u["cache_read"] * PRICE["cache_read"] + u["output"] * PRICE["output"]) / 1_000_000


def ask(client, mode: str, question: str, doc: str | None = None) -> dict:
    """One streamed call. Measures time to first token (how long the user stares at a blank screen)."""
    doc = doc or handbook()
    t0 = time.time()
    first = None
    parts = []
    with client.messages.stream(model=MODEL, max_tokens=200,
                                system=system_blocks(mode, doc),
                                messages=[{"role": "user", "content": question + FORMAT}]) as s:
        for chunk in s.text_stream:
            if first is None:
                first = time.time() - t0
            parts.append(chunk)
        final = s.get_final_message()
    us = final.usage
    u = {"input": us.input_tokens or 0,
         "cache_write": getattr(us, "cache_creation_input_tokens", 0) or 0,
         "cache_read": getattr(us, "cache_read_input_tokens", 0) or 0,
         "output": us.output_tokens or 0}
    text = "".join(parts)
    return {"mode": mode, "answer": text, "usage": u, "cost": cost(u),
            "ttft": first if first is not None else time.time() - t0, "seconds": time.time() - t0}


def parse_number(text: str) -> float | None:
    idx = text.upper().rfind("ANSWER")
    if idx == -1:
        return None
    tail = re.sub(r"[*$,]", "", text[idx:])
    m = re.search(r"-?\d+(?:\.\d+)?", tail)
    return float(m.group()) if m else None


def is_correct(text: str, truth) -> bool:
    got = parse_number(text)
    return got is not None and abs(got - float(truth)) < 0.01


def estimate_tokens(client=None) -> int:
    """Exact count from Anthropic's free count_tokens endpoint; falls back to ~4 chars per token for prose."""
    doc = handbook()
    if client is not None:
        try:
            return client.messages.count_tokens(model=MODEL, system=system_blocks("no_cache", doc),
                                                messages=[{"role": "user", "content": "x"}]).input_tokens
        except Exception:
            pass
    return round(len(doc) / 4)


def estimate_cost(tokens: int, n_questions: int, modes: list[str]) -> dict:
    """Worst case input cost per mode, so you see the bill before you run (lesson from Day 5)."""
    per = {"no_cache": n_questions * tokens * PRICE["input"],
           "cache": tokens * PRICE["cache_write"] + (n_questions - 1) * tokens * PRICE["cache_read"],
           "broken": n_questions * tokens * PRICE["cache_write"]}
    out_cost = n_questions * 200 * PRICE["output"]
    return {m: round((per[m] + out_cost) / 1_000_000, 3) for m in modes}
