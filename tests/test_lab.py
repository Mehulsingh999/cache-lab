import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import lab  # noqa: E402


class FakeStream:
    def __init__(self, usage, text):
        self.usage, self.text = usage, text

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    @property
    def text_stream(self):
        yield from [self.text[:5], self.text[5:]]

    def get_final_message(self):
        return SimpleNamespace(usage=SimpleNamespace(**self.usage))


class FakeClient:
    """Simulates the API's cache: same prefix before the marker -> read, otherwise write."""
    def __init__(self):
        self.seen = set()
        self.messages = self

    def stream(self, model, max_tokens, system, messages, **kwargs):
        cached = [b for b in system if "cache_control" in b]
        if not cached:
            return FakeStream(dict(input_tokens=10000, cache_creation_input_tokens=0, cache_read_input_tokens=0,
                                   output_tokens=20), "Answer.\nANSWER: 14")
        prefix = "".join(b["text"] for b in system)
        hit = prefix in self.seen
        self.seen.add(prefix)
        return FakeStream(dict(input_tokens=20, cache_creation_input_tokens=0 if hit else 10000,
                               cache_read_input_tokens=10000 if hit else 0, output_tokens=20), "Answer.\nANSWER: 14")


def test_handbook_is_big_enough_to_cache():
    assert len(lab.handbook()) / 4 > 4096  # well over every model's minimum cacheable size
    assert len(lab.questions()) == 10


def test_cache_mode_writes_once_then_reads():
    c = FakeClient()
    rs = [lab.ask(c, "cache", "q") for _ in range(3)]
    assert rs[0]["usage"]["cache_write"] == 10000 and rs[0]["usage"]["cache_read"] == 0
    assert all(r["usage"]["cache_read"] == 10000 for r in rs[1:])
    assert rs[1]["cost"] < rs[0]["cost"] / 5


def test_timestamp_breaks_the_cache():
    c = FakeClient()
    rs = [lab.ask(c, "broken", "q") for _ in range(3)]
    assert all(r["usage"]["cache_read"] == 0 and r["usage"]["cache_write"] == 10000 for r in rs)
    nc = lab.ask(FakeClient(), "no_cache", "q")
    assert rs[2]["cost"] > nc["cost"]  # a broken cache costs MORE than no cache


def test_prefix_order():
    blocks = lab.system_blocks("broken", "DOC", now="2026-01-01")
    assert "Current time" in blocks[0]["text"] and "cache_control" in blocks[1]
    assert "cache_control" not in str(lab.system_blocks("no_cache", "DOC"))


def test_costs_and_parsing():
    full = lab.cost({"input": 1_000_000, "cache_write": 0, "cache_read": 0, "output": 0})
    read = lab.cost({"input": 0, "cache_write": 0, "cache_read": 1_000_000, "output": 0})
    assert round(read / full, 2) == 0.10
    assert lab.is_correct("blah\nANSWER: 45", 45) and not lab.is_correct("no", 45)
    est = lab.estimate_cost(10000, 10, lab.MODES)
    assert est["cache"] < est["no_cache"] < est["broken"]


def test_parse_number_handles_markdown_and_units():
    assert lab.parse_number("**ANSWER:** 45") == 45
    assert lab.parse_number("ANSWER: **45 days**") == 45
    assert lab.parse_number("Answer: 30 minutes") == 30
    assert lab.parse_number("no answer here") is None


def test_instructions_do_not_bleed_into_handbook():
    # The API joins system text blocks with NO separator, so INSTRUCTIONS must not end
    # right next to HANDBOOK's first word, and must not itself mention ANSWER.
    assert "ANSWER:" not in lab.INSTRUCTIONS.upper()
    assert lab.INSTRUCTIONS.endswith("\n\n")
    joined = "".join(b["text"] for b in lab.system_blocks("no_cache", "DOC"))
    assert "\n\nHANDBOOK" in joined


def test_ask_appends_format_to_question():
    c = FakeClient()
    sent = {}
    real_stream = c.stream

    def spy(*a, **kw):
        sent["messages"] = kw["messages"]
        return real_stream(*a, **kw)

    c.stream = spy
    lab.ask(c, "no_cache", "How many days?")
    assert sent["messages"][0]["content"] == "How many days?" + lab.FORMAT
