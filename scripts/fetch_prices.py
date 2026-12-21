#!/usr/bin/env python3
"""Find a Yahoo symbol for every instrument the Homm data names, and cache its daily prices.

Usage: .venv/bin/python -I scripts/fetch_prices.py      (re-runs only fetch what is missing)
Reads data/homm/derived/portfolio_snapshots.csv and events.csv; writes data/prices/ and
data/homm/derived/instruments.csv (isin, currency, symbol, first/last price date, rows).
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402

from signal_audit_and_copy import prices  # noqa: E402

DERIVED = ROOT / "data/homm/derived"
snap = pd.read_csv(DERIVED / "portfolio_snapshots.csv")
events = pd.read_csv(DERIVED / "events.csv")

currency, ticker = defaultdict(Counter), {}
for r in snap.dropna(subset=["isin"]).itertuples():
    if isinstance(r.currency, str):
        currency[r.isin][r.currency] += 1
for r in events.dropna(subset=["isin"]).itertuples():
    if isinstance(r.currency, str):
        currency[r.isin][r.currency] += 1
    if isinstance(r.ticker, str) and r.isin not in ticker:
        ticker[r.isin] = r.ticker
isins = sorted(set(snap["isin"].dropna()) | set(events["isin"].dropna()))
print(f"{len(isins)} ISINs", flush=True)

rows = []
for n, isin in enumerate(isins, 1):
    cur = currency[isin].most_common(1)[0][0] if currency[isin] else ""
    sym = prices.symbol_for_isin(isin, cur, ticker.get(isin, ""))
    first = last = ""
    days = 0
    if sym:
        h = prices.history(sym, max_age_days=3)
        if not h.empty:
            first, last, days = h.index[0].date().isoformat(), h.index[-1].date().isoformat(), len(h)
    rows.append({"isin": isin, "currency": cur, "ticker_hint": ticker.get(isin, ""), "symbol": sym or "",
                 "first": first, "last": last, "days": days})
    if n % 25 == 0:
        print(f"{n}/{len(isins)} done, {sum(1 for r in rows if r['days'])} with prices", flush=True)

# The currency each listing trades in, and the daily rates from it into the newsletter's currency.
pairs = set()
for r in rows:
    r["listed_currency"] = prices.listing_currency(r["symbol"]) if r["days"] else ""
    if r["listed_currency"] and r["currency"]:
        a, b = prices._unit(r["listed_currency"])[0], prices._unit(r["currency"])[0]
        if a and b and a != b:
            pairs.add((a, b))
for a, b in sorted(pairs):
    prices.history(f"{a}{b}=X", start="2017-01-01", max_age_days=3)
print(f"listing currencies done; {len(pairs)} exchange-rate series: {sorted(pairs)}")

with (DERIVED / "instruments.csv").open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"done: {sum(1 for r in rows if r['symbol'])} with a symbol, {sum(1 for r in rows if r['days'])} with prices, of {len(rows)}")
