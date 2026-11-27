# Cache Lab · Build #6

A store assistant sends the same 11k-token operations handbook with every staff question.
This lab sends 10 questions three ways and measures the bill and the wait:

| Mode | What happens |
| --- | --- |
| `no_cache` | handbook billed at full price every time |
| `cache` | handbook marked with `cache_control`: written once (1.25x), then read at 0.1x |
| `broken` | same, but a timestamp sits before the handbook, so the prefix changes and the cache is never read |

## Run (Windows PowerShell, one line at a time)

```
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
notepad .env
python diagnose.py
python compare.py
streamlit run app.py
```

Put your real key only in `.env` (git ignores it), never in `.env.example`.
`compare.py` prints the estimated cost and asks before spending anything (about $1 for the full run).

## Files
- `lab.py`: the three prompt layouts, the streamed call, usage and cost
- `compare.py`: the 10-question run and the table for the post
- `app.py`: ask a question, ask it again, watch the cache read appear
- `scripts/make_handbook.py`: regenerates the handbook and questions
- `tests/`: `python -m pytest -q` (no API calls)
