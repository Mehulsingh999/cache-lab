"""Builds sample_data/handbook.md (~20k tokens) and sample_data/questions.json.

A store operations handbook: the kind of long, stable document every support or staff assistant
sends with every question. Deterministic (seeded), so everyone gets the same file.
Run:  python scripts/make_handbook.py
"""
import json
import pathlib
import random

R = random.Random(6)
OUT = pathlib.Path(__file__).resolve().parents[1] / "sample_data"

DEPTS = ["Beverages", "Snacks", "Dairy", "Frozen", "Bakery", "Produce", "Household", "Personal Care",
         "Electronics", "Pet", "Seasonal", "Pharmacy Front"]
STORES = ["Downtown", "Lakeside", "Northgate", "Riverside", "Uptown"]
TOPICS = [
    ("Receiving", "Deliveries for {d} are accepted between {a} and {b}. The receiver checks every case against the "
     "packing slip, counts units on at least {p}% of cases, and rejects any case with a damaged seal. Shortages over "
     "{s} units are reported to the vendor within {h} hours using the shortage form."),
    ("Returns", "Customers may return unopened {d} items within {n} days with a receipt. Opened items are accepted "
     "within {o} days only if defective. Without a receipt, the store offers store credit at the lowest price in the "
     "last {l} days. Returns above ${v} need a shift lead's approval."),
    ("Markdowns", "{d} items within {e} days of their sell-by date are marked down {m}%. A second markdown of {m2}% "
     "applies on the final day. Markdown labels are printed from the handheld and placed over, not next to, the "
     "original price."),
    ("Shrink", "Any {d} count difference above {t}% between system and shelf triggers a recount within {h2} hours. "
     "Two recounts with the same difference are logged as shrink. Shrink above ${sv} in one week is escalated to "
     "the district manager."),
    ("Reordering", "The reorder point for fast-moving {d} items is {r} days of cover. Orders placed before {c} arrive "
     "on the next delivery day. Emergency orders are allowed {em} times per month per store."),
    ("Safety", "{d} aisles are walked every {w} minutes during open hours. Spills are marked with a cone within "
     "{cm} minutes and logged. Pallets in the {d} backroom may not be stacked above {ph} feet."),
]
FILLER = ("Associates record each step in the store log. If a situation is not covered here, the associate asks the "
          "shift lead, and the shift lead decides and writes the decision in the log so the handbook can be updated. "
          "Training on this section is part of the first-week checklist and is refreshed every quarter. ")


def hours():
    a = R.choice([5, 6, 7, 8])
    b = a + R.choice([4, 5, 6])
    fmt = lambda h: f"{h}:00 AM" if h < 12 else ("12:00 PM" if h == 12 else f"{h - 12}:00 PM")
    return fmt(a), fmt(b)


def main():
    OUT.mkdir(exist_ok=True)
    facts, lines = {}, ["# Store Operations Handbook", "",
                        "This handbook applies to all five stores: " + ", ".join(STORES) + ". "
                        "Store-specific exceptions are listed at the end of each department.", ""]
    for d in DEPTS:
        lines += [f"## {d}", ""]
        for name, tpl in TOPICS:
            a, b = hours()
            v = dict(d=d, a=a, b=b, p=R.choice([10, 15, 20, 25]), s=R.choice([2, 3, 5, 6]), h=R.choice([12, 24, 48]),
                     n=R.choice([14, 21, 30, 45, 60]), o=R.choice([7, 10, 14]), l=R.choice([30, 60, 90]),
                     v=R.choice([50, 75, 100, 150]), e=R.choice([1, 2, 3]), m=R.choice([20, 25, 30, 40]),
                     m2=R.choice([50, 60, 70]), t=R.choice([2, 3, 4, 5]), h2=R.choice([4, 8, 24]),
                     sv=R.choice([200, 300, 500]), r=R.choice([3, 4, 5, 7]), c=R.choice(["10:00 AM", "noon", "2:00 PM"]),
                     em=R.choice([1, 2, 3]), w=R.choice([30, 45, 60, 90]), cm=R.choice([2, 3, 5]), ph=R.choice([6, 8, 10]))
            facts[(d, name)] = v
            lines += [f"### {d}: {name}", "", tpl.format(**v), "", FILLER, ""]
        s = R.choice(STORES)
        extra = R.choice([7, 10, 14])
        facts[(d, "exception")] = {"store": s, "extra": extra}
        lines += [f"### {d}: store exceptions", "",
                  f"{s} extends the unopened {d} return window by {extra} days because of its holiday traffic. "
                  "All other stores follow the standard rules above.", "", FILLER, ""]
    (OUT / "handbook.md").write_text("\n".join(lines), encoding="utf-8")

    def f(d, t):
        return facts[(d, t)]
    ex = facts[("Electronics", "exception")]
    qs = [
        ("Under the standard policy, how many days does a customer have to return an unopened Dairy item with a receipt?", f("Dairy", "Returns")["n"]),
        ("What percent markdown applies to Bakery items near their sell-by date (the first markdown)?", f("Bakery", "Markdowns")["m"]),
        ("How many emergency orders per month can a store place for Frozen?", f("Frozen", "Reordering")["em"]),
        ("Every how many minutes are Pet aisles walked during open hours?", f("Pet", "Safety")["w"]),
        ("Above what dollar amount does a Household return need a shift lead's approval?", f("Household", "Returns")["v"]),
        ("What count difference percent triggers a Snacks recount?", f("Snacks", "Shrink")["t"]),
        ("How many days of cover is the reorder point for fast-moving Beverages?", f("Beverages", "Reordering")["r"]),
        ("Within how many hours must a Produce shortage be reported to the vendor?", f("Produce", "Receiving")["h"]),
        ("How high, in feet, can pallets be stacked in the Seasonal backroom?", f("Seasonal", "Safety")["ph"]),
        (f"How many days does a {ex['store']} customer have to return an unopened Electronics item with a receipt?",
         f("Electronics", "Returns")["n"] + ex["extra"]),
    ]
    (OUT / "questions.json").write_text(json.dumps([{"q": q, "answer": a} for q, a in qs], indent=2), encoding="utf-8")
    print(f"handbook.md: {sum(len(x) for x in lines):,} characters; questions.json: {len(qs)} questions")


if __name__ == "__main__":
    main()
