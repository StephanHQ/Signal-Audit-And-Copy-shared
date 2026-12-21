#!/usr/bin/env python3
"""What following every trade would have done to an account, next to the S&P 500 and the DAX.

He has printed no size per position since November 2020 (only weights per category), so this assumes the simplest:
the same amount in every open position, the whole capital invested (longs and shorts together = 100%), rebalanced
daily. A trade counts from his entry price (or, for one already open before the first table read, from that table's
date) to its exit in trades.csv. Returns are in each instrument's own currency, before costs and dividends. Trades
without market prices are left out.

Usage: .venv/bin/python -I sources/homm/portfolio.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "sources/homm")]
from signal_audit_and_copy import prices  # noqa: E402
from build_trades import table_dates  # noqa: E402

D = ROOT / "data/homm/derived"
BENCHMARKS = {"S&P 500 (price index)": "^GSPC", "S&P 500 with dividends": "^SP500TR", "DAX (with dividends)": "^GDAXI"}


def closes(sym: str, cur: str, k: float) -> pd.Series:
    """Daily closes of a listing as build_trades prices it: in the newsletter's currency (and unit, pence or
    pounds) for the trade, times the listing's fixed ratio."""
    h = prices.history(sym, offline=True)
    listed = prices.listing_currency(sym, offline=True) if not h.empty else ""
    if not h.empty and isinstance(cur, str) and cur and listed and prices._unit(listed) != prices._unit(cur):
        h = prices.convert(h, listed, cur, offline=True)
        if h is None:
            return pd.Series(dtype=float)
    return h["Close"].dropna() * k if not h.empty else pd.Series(dtype=float)


def position_returns(t: pd.DataFrame, tdate: dict, p0: pd.Timestamp, scale: dict) -> dict:
    """Daily returns of every trade while it is held (a short's sign turned), keyed by trade_id."""
    out = {}
    for _, r in t.iterrows():
        sym = r["symbol"]
        if not isinstance(sym, str) or not sym or (r["status"] == "closed" and pd.isna(r["exit_price"])):
            continue
        c = closes(sym, r["currency"], scale.get((r["isin"], sym, r["currency"], r["listing"]), 1.0))
        if c.empty:
            continue
        known = isinstance(r["open_date"], str)
        own = pd.Timestamp(r["open_date"]) if known else tdate[r["first_table"]]
        start = max(own.normalize(), p0)
        end = pd.Timestamp(r["close_date"]).normalize() if r["status"] == "closed" else c.index[-1]
        if known and own >= p0 and pd.notna(r["return_pct"]):
            # His entry on today's share basis: what build_trades priced the return from.
            sign = 1 if r["side"] == "long" else -1
            base, path = r["exit_price"] / (1 + sign * r["return_pct"] / 100), c[(c.index >= start) & (c.index <= end)]
        else:
            before = c[c.index <= start]
            if before.empty:
                continue
            base, path = float(before.iloc[-1]), c[(c.index > start) & (c.index <= end)]
        if r["status"] == "closed":
            path = path[path.index < end]
            path = pd.concat([path, pd.Series([r["exit_price"]], index=[end])])
        if path.empty:
            continue
        vals = pd.concat([pd.Series([base]), path.reset_index(drop=True)])
        ret = pd.Series((vals.values[1:] / vals.values[:-1]) - 1, index=path.index)
        out[r["trade_id"]] = (-ret if r["side"] == "short" else ret).rename(r["trade_id"])
    return out


def summary(equity: pd.Series) -> dict:
    days = (equity.index[-1] - equity.index[0]).days
    total = equity.iloc[-1] / equity.iloc[0] - 1
    return {"since start": f"{total * 100:+.1f}%", "per year": f"{((1 + total) ** (365.25 / days) - 1) * 100:+.1f}%",
            "worst drop": f"{(equity / equity.cummax() - 1).min() * 100:.1f}%"}


def by_year(equity: pd.Series) -> pd.Series:
    ends = equity.groupby(equity.index.year).last()
    starts = pd.concat([pd.Series([equity.iloc[0]], index=[ends.index[0]]), ends.shift(1).dropna()])
    return (ends / starts.reindex(ends.index) - 1) * 100


def main():
    t = pd.read_csv(D / "trades.csv")
    tdate = table_dates(pd.read_csv(D / "portfolio_snapshots.csv"))
    p0 = min(tdate.values())
    lst = pd.read_csv(D / "listings.csv")
    sc = pd.to_numeric(lst["scale"], errors="coerce")
    # Keyed with the way the listing was found too: two table rows can carry one ISIN (his own slip) with
    # different ratios to the same listing.
    scale = {(i, s, c, h): float(v) for i, s, c, h, v in zip(lst["instrument"], lst["symbol"], lst["currency_used"],
                                                              lst["how"], sc) if pd.notna(v) and v != 1}

    rets = position_returns(t, tdate, p0, scale)
    side = t.set_index("trade_id")["side"]
    R = pd.DataFrame(rets).sort_index()
    R = R[R.index >= p0]
    jumps = R.stack()
    jumps = jumps[jumps.abs() > 0.5]
    print(f"Position-days moving more than 50%: {len(jumps)}", dict(list(jumps.round(2).items())[:8]))

    # Check: a long trade's daily returns, compounded, give back its return in trades.csv.
    chk = t[(t["side"] == "long") & t["open_date"].notna() & t["return_pct"].notna() & t["trade_id"].isin(R.columns)]
    chk = chk[pd.to_datetime(chk["open_date"]) >= p0]
    bad = [i for i, r in zip(chk["trade_id"], chk["return_pct"]) if abs(((1 + R[i].dropna()).prod() - 1) * 100 - r) > 0.05]
    print(f"Trades priced: {len(R.columns)} of {len(t)}; check on {len(chk)} long trades: {len(bad)} differ {bad[:5]}")

    longs = [c for c in R.columns if side[c] == "long"]
    shorts = [c for c in R.columns if side[c] == "short"]
    n = R.notna().sum(axis=1)
    print(f"From {p0.date()} to {R.index[-1].date()}: on average {n.mean():.0f} positions held, "
          f"{(R[longs].notna().sum(axis=1) / n).mean() * 100:.0f}% of them long")

    def grow(daily: pd.Series) -> pd.Series:
        """An account worth 1 on the first table's date, growing with the day's average return."""
        daily = daily.fillna(0)
        daily = daily.reindex(daily.index.union([p0])).fillna(0)
        daily[p0] = 0.0
        return (1 + daily).cumprod()

    curves = {"Every trade, equal amounts": grow(R.mean(axis=1)),
              "His longs only": grow(R[longs].mean(axis=1)),
              "His shorts only": grow(R[shorts].mean(axis=1))}
    end = R.index[-1]
    for name, sym in BENCHMARKS.items():
        b = prices.history(sym, max_age_days=3)["Close"].dropna()
        b = b[(b.index >= b[b.index <= p0].index[-1]) & (b.index <= end)]
        curves[name] = b
    print()
    print(pd.DataFrame({k: summary(v) for k, v in curves.items()}).T.to_string())
    print()
    years = pd.DataFrame({k: by_year(v) for k, v in curves.items() if k in ("Every trade, equal amounts", "His longs only", "His shorts only", "S&P 500 with dividends", "DAX (with dividends)")})
    print(years.round(1).to_string())
    out = pd.DataFrame(curves).ffill()
    out.to_csv(D / "portfolio_estimate.csv", float_format="%.6f")


if __name__ == "__main__":
    main()
