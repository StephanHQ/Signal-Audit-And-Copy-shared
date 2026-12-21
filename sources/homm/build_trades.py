#!/usr/bin/env python3
"""Build the Homm track record: one row per trade, checked against market prices.

Usage (from the repository root): .venv/bin/python -I sources/homm/build_trades.py

Inputs (data/homm/derived/, all made by the other scripts in this folder):
    portfolio_snapshots.csv   the model portfolio as printed in each monthly issue (parse_issues.py)
    events.csv                opens, adds, closes, stop changes from the e-mail updates (parse_updates.py)
    instruments.csv           ISIN -> Yahoo symbol (scripts/fetch_prices.py), prices in data/prices/
Outputs (data/homm/derived/):
    trades.csv                one row per trade, see FIELDS
    snapshot_checks.csv       every printed "current price" next to the market close on the table's date
    track_record.md           the summary: what was checked, how it came out, what could not be checked

What a trade is. A position (ISIN, side) that stands in consecutive monthly tables is one trade; it may be
missing from one table in between (a reading gap). A position that leaves and later comes back is a new trade.
- Entry date: the update that opened it (open/add) in the weeks before its first table. A trade already in the
  first table read (2020-07) may have opened before the updates start (2020-03); then the entry date is unknown.
- Entry price: the newsletter's own "Einstand" from the first table (and the averaged one from the last table,
  when the position was added to). It is checked against the day's market range on the entry date and the next
  trading day (an update sent after 22:00 counts from 08:00 the next morning).
- Exit: a closing update in the window between the last table that lists it and the next one (at the date and
  price he states, when the update reports a fill afterwards; else the close of the update's day); else the first
  day in that window on which the market crossed the stop in force that day (exit at the stop, or at the open when
  the price gapped through it); else unknown, and then the market close on the next table's date is used and
  the row says so. A stop counts from the trading day after the update that set it, and "kein Stoppkurs",
  "ohne", "Manueller Stopp" or "Stopp entfällt" take it away.
- Basis: when his printed prices stand at one steady ratio to the market's in every table of the trade (Yahoo
  has adjusted the history for a later spin-off, say), his entry and stops are put on the market's basis.
- Return: from the newsletter's averaged entry to the exit, long = exit / entry - 1, short = 1 - exit / entry,
  in the instrument's currency, before costs, dividends and fees.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from signal_audit_and_copy import prices  # noqa: E402

D = ROOT / "data/homm/derived"
OFFLINE = "--offline" in sys.argv  # use only prices already cached
FIELDS = ["trade_id", "status", "side", "name", "isin", "symbol", "listing", "currency", "category",
          "first_table", "last_table", "open_date", "open_source", "entry_reported", "entry_avg_reported",
          "entry_check", "entry_market_low", "entry_market_high",
          "close_date", "exit_reason", "exit_price", "return_pct", "holding_days",
          "last_reported_return", "last_table_price", "adds", "reduces", "notes"]
STOPWORDS = {"inc", "corp", "corporation", "plc", "ltd", "limited", "ag", "se", "sa", "nv", "co", "company",
             "holdings", "holding", "group", "the", "adr", "n", "v", "s", "a", "p", "l", "c", "spa", "asa", "ab",
             "oyj", "etf", "etc", "ucits"}


# Words the tables put in front of a name to say what kind of position it is, and footnote marks after it.
PREFIX = re.compile(r"^\s*(?:pair\s*trade|wachstumswert|valuation|derivat)\s+", re.I)
FOOTNOTE = re.compile(r"(?<=[A-Za-z.])[\d¹²³⁴⁵⁶⁷⁸⁹⁰*]+(?=\s|$)")
PAIR = re.compile(r"^\s*pair\s*trade", re.I)
TOL = 0.03  # a printed price within 3 % of the market close counts as matching
# A stop note that takes the stop away, and one that puts it at the entry ('Stoppkurs 1: Einstiegskurs').
NO_STOP = re.compile(r"^\s*(?:keinen?|kein(?:en)?\s+stopp\w*|ohne(?:\s+stopp\w*)?|[-–]|manueller\s+stopp|"
                     r"stopp\w*\s+entfällt|entfällt)\s*$", re.I)
TABLE_NO_STOP = re.compile(r"ohne\s+stopp|kein\w*\s+stopp", re.I)
AT_ENTRY = re.compile(r"^\s*(?:einstiegskurs|einstandskurs|einstand)\b", re.I)


def clean_name(name) -> str:
    return FOOTNOTE.sub("", PREFIX.sub("", str(name))).strip()


def name_key(name) -> str:
    words = [w for w in re.sub(r"[^a-z0-9 ]", " ", clean_name(name).lower().replace("&", " ")).split() if w not in STOPWORDS]
    return " ".join(words[:2])


def load():
    snap = pd.read_csv(D / "portfolio_snapshots.csv")
    events = pd.read_csv(D / "events.csv")
    inst = pd.read_csv(D / "instruments.csv") if (D / "instruments.csv").exists() else pd.DataFrame(columns=["isin", "symbol"])
    # Rows from 2020 that carry only a ticker get the ISIN another row with the same name has.
    snap["nk"], events["nk"] = snap["name"].map(name_key), events["name"].map(name_key)
    by_name = {}
    for frame in (snap, events):
        for nk, g in frame.dropna(subset=["isin"]).groupby("nk"):
            by_name.setdefault(nk, g["isin"].mode()[0])
    # ... or, failing that, the ISIN the updates give for the same ticker ('Catabasia', a typo, is CATB).
    tick = events.dropna(subset=["isin", "ticker"])
    tick = tick.groupby(tick["ticker"].astype(str).str.upper().str.split(":").str[-1])["isin"].agg(set)
    by_ticker = {t: next(iter(v)) for t, v in tick.items() if len(v) == 1}
    snap_tick = snap["ticker"].astype(str).str.upper().str.split(":").str[-1].where(snap["ticker"].notna())
    snap["isin_res"] = snap["isin"].fillna(snap["nk"].map(by_name)).fillna(snap_tick.map(by_ticker))
    snap["lkey"] = snap["isin_res"].fillna("TICKER:" + snap["ticker"].fillna(snap["nk"]))
    pair = snap["name"].astype(str).str.match(PAIR)
    snap["key"] = snap["lkey"].where(~pair, "PAIR:" + snap["lkey"])
    snap["cur_label"] = snap["currency"].fillna("").astype(str)
    events["key"] = events["isin"].fillna(events["nk"].map(by_name))
    events["date"] = pd.to_datetime(events["update_date"])
    symbols = dict(zip(inst["isin"], inst["symbol"].fillna("")))
    if OFFLINE or not symbols:
        # Without instruments.csv: the choices already cached in data/prices/symbols.json, no network.
        cur = snap.dropna(subset=["isin"]).groupby("isin")["currency"].agg(lambda c: c.mode()[0] if len(c.dropna()) else "")
        for isin in set(snap["isin"].dropna()) | set(events["isin"].dropna()):
            symbols.setdefault(isin, prices.symbol_for_isin(isin, cur.get(isin, "") or "", offline=True) or "")
    return snap, events, symbols


def table_dates(snap) -> dict:
    """The date each table's prices are from; when the issue gives none, the 8th of its month (its usual date)."""
    out = {}
    for issue, g in snap.groupby("issue"):
        v = g["as_of"].dropna()
        out[issue] = pd.Timestamp(v.iloc[0][:10]) if len(v) else pd.Timestamp(issue + "-08")
    return out


def episodes(snap, issues):
    pos = {i: n for n, i in enumerate(issues)}
    for (key, side), g in snap.groupby(["key", "side"]):
        present = sorted(g["issue"].unique(), key=pos.get)
        run = [present[0]]
        for i in present[1:]:
            if pos[i] - pos[run[-1]] <= 2:  # one table may miss it
                run.append(i)
            else:
                yield key, side, run, g
                run = [i]
        yield key, side, run, g


def day_range(h: pd.DataFrame, day: pd.Timestamp, days: int = 2):
    """Low and high over `day` and the following trading days (the entry may fall on the next morning)."""
    w = h[(h.index >= day.normalize())].head(days)
    if w.empty:
        return None, None
    return float(w["Low"].min()), float(w["High"].max())


def close_on(h: pd.DataFrame, day: pd.Timestamp):
    w = h[h.index <= day.normalize()]
    return float(w["Close"].iloc[-1]) if len(w) else None


def stop_events(ev: pd.DataFrame, after: pd.Timestamp, until: pd.Timestamp | None, entry) -> pd.DataFrame:
    """The stops he set for one trade from the updates after `after` (and up to `until`): a price, or none (NaN)
    where he took the stop away. 'Stoppkurs 1: Einstiegskurs' is a stop at the entry price `entry`."""
    e = ev[ev["action"].isin(["stop_change", "open", "add"]) & (ev["date"] > after)]
    if until is not None:
        e = e[e["date"] <= until]
    e = e.copy()
    note = e["stop_note"].fillna("").astype(str) if "stop_note" in e else pd.Series("", index=e.index)
    if entry is not None:
        e.loc[e["stop_price"].isna() & note.str.match(AT_ENTRY), "stop_price"] = float(entry)
    removed = e["stop_price"].isna() & note.map(lambda x: bool(NO_STOP.match(x))).astype(bool)
    return e[e["stop_price"].notna() | removed][["date", "stop_price"]]


def first_stop_hit(h: pd.DataFrame, stops: pd.DataFrame, side: str, factor, after: pd.Timestamp):
    """The first trading day after `after` on which the market crossed the stop in force that day, and the exit
    price (the stop, or the day's open when the price gapped through it). A stop set by an update counts from the
    next trading day; a stop of NaN means he took the stop away. `factor(day)` turns a stop printed on that day
    onto the share basis of `h`. None if no hit."""
    s = stops.sort_values("date", kind="stable")
    for day, row in h[h.index > after].iterrows():
        known = s[s["date"].dt.normalize() < day]
        if known.empty or pd.isna(known["stop_price"].iloc[-1]):
            continue
        stop = float(known["stop_price"].iloc[-1]) / factor(known["date"].iloc[-1])
        if (row["Low"] <= stop) if side == "long" else (row["High"] >= stop):
            o = float(row["Open"])
            return day, (min(stop, o) if side == "long" else max(stop, o))
    return None


def basis_factor(ratios: list[float]) -> float:
    """The steady ratio of his printed prices to the market's over one trade's tables, or 1.0 when there is none.
    Two tables within 6 % of each other always look steady, so two need a gap a spin-off makes (over 10 %); from
    three tables on, a steady gap over 3 % will do. Smaller gaps are timing or noise."""
    if len(ratios) < 2:
        return 1.0
    med = float(pd.Series(ratios).median())
    gap = abs(med - 1) > (0.10 if len(ratios) == 2 else TOL)
    return med if gap and all(abs(x / med - 1) <= TOL for x in ratios) else 1.0


def close_by_update(closes: pd.DataFrame, h: pd.DataFrame, to_market, reason: str, last_known: bool):
    """(date, exit price, reason) for a trade his update closes. When the update reports the fill afterwards
    ('am 12.01.2021 mit USD 2,32 ausgestoppt', a hand-read row with time_stated and price_stated), that date and
    price; else the close of the update's day, standing in for his rule (the price a few minutes after the e-mail),
    or with `last_known` the last close before it when the market data end earlier (a delisting).
    `to_market(day)` turns a price printed on that day onto the share basis of `h`."""
    c = closes.sort_values("date", kind="stable").iloc[0]
    stated = c.get("price_stated")
    when = pd.to_datetime(c.get("time_stated"), errors="coerce") if pd.notna(c.get("time_stated")) else pd.NaT
    if pd.notna(stated) and pd.notna(when):
        return when, float(stated) / to_market(when), f"{reason} (stopped out on the day and at the price he reports)"
    if h.empty:
        return c["date"], None, reason
    after = h[h.index >= c["date"].normalize()]
    if not after.empty:
        return c["date"], float(after["Close"].iloc[0]), reason
    return c["date"], (close_on(h, c["date"]) if last_known else None), reason


SIMPLE_RATIOS = [n for k in range(1, 21) for n in (k, 1 / k)] + [100, 0.01]


def resolve_listings(snap, symbols, hist, tdate):
    """Which market listing stands for each instrument as the tables quote it.

    Per (instrument, currency the table names) the printed current prices are compared with the market close
    on each table's date. The first of these that matches at least half of the printed prices within 3 % is
    used, and the row in listings.csv says which one it was:
      1. the listing chosen for the ISIN (scripts/fetch_prices.py);
      2. another listing of the same ISIN;
      3. a listing found by the instrument's name (an ISIN of the local share with prices of the US one, say);
      4. the same listing in pounds instead of pence, or the other way round (a wrong unit in the table);
      5. the same listing in its own currency (a wrong currency in the table), typically within 1.5 %;
      6. a listing of the ISIN whose prices differ by one fixed ratio in every month (an ADR that stands for 5
         shares, an old price Yahoo has adjusted): its prices times that ratio, if at least 3 months show it, or
         2 months and a plain ratio such as 5 or 1/8. A ratio that is not plain counts only when his printed
         prices moved by more than twice the tolerance: between two prices that stand still any ratio is steady
         (a T-Bill printed at 98.28 for four months, under the ISIN of a corporate bond fund, in 2023).
    None matching: the instrument gets no market prices, so no wrong listing can make up a return.
    """
    chosen, report = {}, []
    priced = snap.dropna(subset=["current_price"])
    for (lkey, cur), g in priced.groupby(["lkey", "cur_label"]):
        days = [tdate[i] for i in g["issue"]]
        printed = [float(v) for v in g["current_price"]]
        isin = "" if lkey.startswith("TICKER:") else lkey
        name = clean_name(g["name"].mode()[0])
        want = prices.CURRENCY_ALIASES.get(cur, cur)
        seen, tried, origin = set(), [], {}

        def score(sym, as_cur, source):
            h = hist(sym, as_cur)
            if h.empty:
                return None
            ratios = []
            for day, price in zip(days, printed):
                m = close_on(h, day)
                if m:
                    ratios.append(price / prices.split_factor(sym, day.date().isoformat()) / m)
            if not ratios:
                return None
            dev = [abs(r - 1) for r in ratios]
            return {"symbol": sym, "currency": as_cur, "scale": 1.0, "ratios": ratios, "source": source,
                    "matched": sum(d <= TOL for d in dev), "compared": len(ratios), "best": min(dev),
                    "typical": sorted(dev)[len(dev) // 2]}

        def best_of(pairs, strict, source):
            ok = []
            for sym, as_cur in pairs:
                if not sym or (sym, as_cur) in seen:
                    continue
                seen.add((sym, as_cur))
                origin.setdefault(sym, source)
                sc = score(sym, as_cur, origin[sym])
                if sc is None:
                    continue
                tried.append(sc)
                # A single printed price is a thin proof: from another listing it must match within 1 %.
                if sc["matched"] / sc["compared"] >= 0.5 and (not strict or sc["compared"] >= 2 or sc["best"] <= 0.01):
                    ok.append(sc)
            # On a tie the earlier candidate wins: they come in order (the table's currency, then the home market).
            return max(ok, key=lambda x: (x["matched"] / x["compared"], x["compared"])) if ok else None

        def ordered(cands, limit):
            cands = [c for c in cands if c[0] and (len(c) < 3 or c[2] in ("EQUITY", "ETF", None))]
            home = prices.HOME_SUFFIX.get(isin[:2], "") if isin else ""
            cands.sort(key=lambda c: (prices.EXCHANGE_CURRENCY.get(c[1]) != want,
                                      not (c[0].endswith(home) if home else "." not in c[0])))
            return [c[0] for c in cands[:limit]]

        primary = symbols.get(isin, "") if isin else ""
        res, how = best_of([(primary, cur)], False, "isin"), "the ISIN's listing"
        if res is None and isin:
            res, how = best_of([(c, cur) for c in ordered(prices.candidates(isin), 4)], True, "isin"), "another listing of the ISIN"
        if res is None:
            found = prices.search(name, offline=OFFLINE) if name else []
            tick = g["ticker"].dropna()
            if len(tick):
                found = found + prices.search(str(tick.iloc[0]).split(":")[-1].strip(), offline=OFFLINE)
            res, how = best_of([(c, cur) for c in ordered(found, 4)], True, "name"), f"found by name ({name})"
            short = name_key(name)
            if res is None and short and short != name.lower():
                found = prices.search(short, offline=OFFLINE)
                res, how = best_of([(c, cur) for c in ordered(found, 4)], True, "name"), f"found by name ({short})"
        # The listing of the ISIN first, so a wrong unit or currency does not hand the instrument to an ADR.
        syms = sorted(dict.fromkeys(t["symbol"] for t in tried), key=lambda x: x != primary)
        if res is None and cur in ("GBP", "GBp"):
            flip = "GBp" if cur == "GBP" else "GBP"
            for x in syms:
                res = best_of([(x, flip)], False, "unit")
                if res:
                    how = f"the table says {cur}, its prices are in {flip}"
                    break
        if res is None:
            pairs = [(x, prices.listing_currency(x, offline=OFFLINE)) for x in syms]
            pairs = [(x, c) for x, c in pairs if c and prices._unit(c) != prices._unit(cur)]
            # Prices of another currency can come close by chance (an ADR for 8 Hong Kong shares at 7.8 HKD to
            # the dollar is 2.6 % away), so a currency the table does not name must match within 1.5 %.
            for pair in pairs:
                res = best_of([pair], True, "as listed")
                if res and res["typical"] <= 0.015:
                    break
                res = None
            how = f"the table says {cur or 'no currency'}, its prices are in {res['currency']}" if res else ""
        if res is None:
            for t in tried:
                r = sorted(t["ratios"])
                med = r[len(r) // 2] if len(r) % 2 else (r[len(r) // 2 - 1] + r[len(r) // 2]) / 2
                steady = sum(abs(x / med - 1) <= TOL for x in r) / len(r)
                plain = any(abs(med / v - 1) <= 0.015 for v in SIMPLE_RATIOS)
                # Only a listing of the ISIN itself: a listing found by name could be another company whose
                # price merely stood still (a stale quote against a bond near 100).
                moved = min(printed) > 0 and max(printed) / min(printed) - 1 > 2 * TOL
                if (t["source"] == "isin" and steady >= 0.8 and (plain or moved)
                        and (t["compared"] >= 3 or (t["compared"] == 2 and plain))):
                    res = dict(t, scale=med, matched=sum(abs(x / med - 1) <= TOL for x in r))
                    how = f"market prices x {med:.4g} (one fixed ratio in every month: ADR, unit or adjusted history)"
                    break
        if res is None:
            how = "no listing matches his prices" if tried else "no market data"
        chosen[(lkey, cur)] = {"symbol": res["symbol"] if res else "", "currency": res["currency"] if res else cur,
                               "scale": res["scale"] if res else 1.0, "how": how}
        report.append({"instrument": lkey, "currency_in_table": cur, "name": name, "rows": len(g),
                       "first_issue": g["issue"].min(), "last_issue": g["issue"].max(),
                       "symbol": res["symbol"] if res else "", "currency_used": res["currency"] if res else "",
                       "scale": round(res["scale"], 6) if res else "",
                       "matched": res["matched"] if res else "", "compared": res["compared"] if res else "",
                       "how": how,
                       "tried": "; ".join(f"{t['symbol']} in {t['currency'] or '?'}: {t['matched']}/{t['compared']}" for t in tried)})
    pd.DataFrame(report).to_csv(D / "listings.csv", index=False)
    return chosen


def main() -> int:
    snap, events, symbols = load()
    issues = sorted(snap["issue"].unique())
    tdate = table_dates(snap)
    latest = issues[-1]
    hist_cache: dict[tuple, pd.DataFrame] = {}
    fx_note: dict[tuple, str] = {}

    def hist(sym, cur=""):
        """Daily prices of `sym`, converted into `cur` (the newsletter's currency for this row) when the
        listing trades in another one."""
        cur = cur if isinstance(cur, str) else ""
        key = (sym, cur)
        if sym and key not in hist_cache:
            h = prices.history(sym, offline=OFFLINE, max_age_days=None if OFFLINE else 3)
            listed = prices.listing_currency(sym, offline=OFFLINE) if not h.empty else ""
            if not h.empty and cur and listed and prices._unit(listed) != prices._unit(cur):
                conv = prices.convert(h, listed, cur, offline=OFFLINE)
                fx_note[key] = f"market prices converted {listed}->{cur}" if conv is not None else f"listed in {listed}, no {listed}->{cur} rate"
                h = conv if conv is not None else pd.DataFrame()
            elif not h.empty and cur and not listed:
                fx_note[key] = "listing currency unknown"
            hist_cache[key] = h
        return hist_cache.get(key, pd.DataFrame())

    scaled: dict[tuple, pd.DataFrame] = {}

    def hist_l(L):
        """Daily prices of a chosen listing, in the currency it was matched in and times its fixed ratio."""
        if not L or not L["symbol"]:
            return pd.DataFrame()
        h = hist(L["symbol"], L["currency"])
        if h.empty or L["scale"] == 1.0:
            return h
        k = (L["symbol"], L["currency"], L["scale"])
        if k not in scaled:
            out = h.copy()
            for c in ("Open", "High", "Low", "Close", "Adj Close"):
                if c in out:
                    out[c] = out[c] * L["scale"]
            scaled[k] = out
        return scaled[k]

    listing = resolve_listings(snap, symbols, hist, tdate)
    rows = []
    for n, (key, side, run, g) in enumerate(episodes(snap, issues), 1):
        first, last = run[0], run[-1]
        rf = g[g["issue"] == first].iloc[0]
        rl = g[g["issue"] == last].iloc[0]
        isin = rl["lkey"] if not rl["lkey"].startswith("TICKER:") else ""
        L = listing.get((rl["lkey"], rl["cur_label"]))
        Lf = listing.get((rf["lkey"], rf["cur_label"]))
        sym, trade_cur = (L["symbol"], L["currency"]) if L else ("", rl["cur_label"])
        h, hf = hist_l(L), hist_l(Lf)
        symf = Lf["symbol"] if Lf else ""
        ev = events[(events["key"] == key) & ((events["side"] == side) | events["side"].isna())]
        # A table that prints 'ohne Stopp' for the position (from 2024-04 on) says no stop is in force on its date:
        # an older stop from the updates no longer counts; a stop set by a later update does.
        no_stop = [tdate[i] for i, txt in zip(g["issue"], g["numbers"].fillna("")) if i in run and TABLE_NO_STOP.search(txt)]
        if no_stop:
            ev = pd.concat([ev, pd.DataFrame({"date": no_stop, "action": "stop_change", "stop_price": float("nan"),
                                              "stop_note": "ohne Stopp", "source": "table"})], ignore_index=True)
        i_first = issues.index(first)
        lo = tdate[issues[i_first - 1]] - pd.Timedelta(days=10) if i_first > 0 else pd.Timestamp("2020-03-01")
        opens = ev[ev["action"].isin(["open", "add"]) & (ev["date"] > lo) & (ev["date"] <= tdate[first] + pd.Timedelta(days=1))]
        open_date = opens["date"].min() if len(opens) else pd.NaT
        first_is_open = bool(len(opens)) and opens.sort_values("date")["action"].iloc[0] == "open"
        notes = [fx_note[(sym, trade_cur)]] if (sym, trade_cur) in fx_note else []
        if L and L["how"] != "the ISIN's listing":
            notes.append(L["how"])
        if key.startswith("PAIR:"):
            notes.append("one leg of a pair trade")
        if pd.isna(open_date):
            notes.append("already in the first table read (2020-07)" if first == issues[0] else "no opening update found")
        category = next((c for c in opens.get("category", pd.Series(dtype=str)).dropna()), "")

        entry_rep = rf["entry_price"] if pd.notna(rf["entry_price"]) else None
        entry_avg = rl["entry_price"] if pd.notna(rl["entry_price"]) else entry_rep
        # The Aug 2025 table repeats the current price as the entry for five rows; take the earlier entry then.
        if entry_avg is not None and rl.get("match") == "columns" and entry_rep is not None and abs(rl["current_price"] - entry_avg) < 1e-9:
            entry_avg = entry_rep
            notes.append(f"entry in the {last} table is a printing error")

        # His prices against the market's in every table of this trade: one steady ratio other than 1 means the
        # market's history is on another basis (Yahoo adjusts the past for a spin-off: Continental's closes before
        # Sep 2025 are about 0.78 of the real ones). His entry and stops are then put on the market's basis.
        basis = 1.0
        if not h.empty:
            ratios = []
            for r_ in g[g["issue"].isin(run)].itertuples():
                m_ = close_on(h, tdate[r_.issue])
                if m_ and pd.notna(r_.current_price):
                    ratios.append(r_.current_price / prices.split_factor(sym, tdate[r_.issue].date().isoformat()) / m_)
            basis = basis_factor(ratios)
            if basis != 1.0:
                notes.append(f"his prices are {basis:.4g} x the market's in every table of this trade (adjusted "
                             "history); his entry and stops are put on the market's basis")
        to_market = lambda d: prices.split_factor(sym, d.date().isoformat()) * basis  # noqa: E731

        entry_check, e_lo, e_hi = "no date", None, None
        if pd.notna(open_date) and not first_is_open:
            entry_check = "averaged entry (opened before the updates, then added to)"
        elif not hf.empty and pd.notna(open_date) and entry_rep is not None:
            # The entry is printed in the first table, on that table's share basis.
            factor = prices.split_factor(symf, tdate[first].date().isoformat())
            e_lo, e_hi = day_range(hf, open_date)
            if e_lo is None:
                entry_check = "no price"
            else:
                # Yahoo's prices are on today's basis; so is `his` after the splits since the table.
                his = entry_rep / factor / (basis if symf == sym else 1.0)
                tol = 0.01 * his  # a little slack for rounding and the open auction
                entry_check = "inside the day's range" if e_lo - tol <= his <= e_hi + tol else "outside the day's range"
        elif hf.empty:
            entry_check = "no market data"

        status = "open" if last == latest else "closed"
        close_date, exit_reason, exit_price = pd.NaT, "", None
        window_lo = tdate[last] - pd.Timedelta(days=2)
        if status == "closed":
            nxt = issues[issues.index(last) + 1]
            window_hi = tdate[nxt] + pd.Timedelta(days=3)
            closes = ev[ev["action"].isin(["close"]) & (ev["date"] >= window_lo) & (ev["date"] <= window_hi)]
            if len(closes):
                close_date, exit_price, exit_reason = close_by_update(closes, h, to_market, "closed by update", True)
            elif not h.empty:
                # The stop in force on each day of the window, from the updates of this trade only.
                stops = stop_events(ev, lo, window_hi, entry_avg)
                hit = first_stop_hit(h[h.index <= window_hi], stops, side, to_market, window_lo) if len(stops) else None
                if hit:
                    close_date, exit_price = hit
                    exit_reason = "stop hit (computed from prices)"
                if not exit_reason:
                    close_date = tdate[nxt]
                    exit_price = close_on(h, close_date)
                    exit_reason = "left the table; no update, no stop crossing found (price on the next table's date)"
            else:
                close_date = tdate[nxt]
                exit_reason = "left the table; no market data"
        else:
            # Still in the latest table, but it may have ended since: his closing update decides; failing that, the
            # first day the market crossed the stop in force that day (updates after the last one read are unknown).
            closes = ev[ev["action"].isin(["close"]) & (ev["date"] >= window_lo)]
            if len(closes):
                close_date, exit_price, exit_reason = close_by_update(closes, h, to_market, "closed by update after the latest table", False)
            elif not h.empty:
                stops = stop_events(ev, lo, None, entry_avg)
                hit = first_stop_hit(h, stops, side, to_market, window_lo) if len(stops) else None
                if hit:
                    close_date, exit_price = hit
                    exit_reason = "stop hit after the latest table (computed from prices)"
            if exit_reason:
                status = "closed"
            elif not h.empty:
                exit_price = float(h["Close"].iloc[-1])
                close_date = h.index[-1]
                exit_reason = "still open (latest market close)"

        ret = None
        if exit_price is not None and entry_avg:
            # Exit prices from Yahoo are on today's share basis; the entry is printed in the last table, on
            # that table's basis, so only the splits after it apply.
            entry_today = entry_avg / (to_market(tdate[last]) if sym else 1.0)
            ret = (exit_price / entry_today - 1) * 100 if side == "long" else (1 - exit_price / entry_today) * 100
        start = open_date if pd.notna(open_date) else tdate[first]
        end = close_date if pd.notna(close_date) else pd.Timestamp.today()
        rows.append({
            "trade_id": f"H{n:04d}", "status": status, "side": side, "name": clean_name(rl["name"]), "isin": isin,
            "symbol": sym, "listing": L["how"] if L else "", "currency": trade_cur, "category": category,
            "first_table": first, "last_table": last,
            "open_date": open_date.date().isoformat() if pd.notna(open_date) else "",
            "open_source": "update" if pd.notna(open_date) else "",
            "entry_reported": entry_rep if entry_rep is not None else "", "entry_avg_reported": entry_avg if entry_avg is not None else "",
            "entry_check": entry_check,
            "entry_market_low": round(e_lo, 4) if e_lo is not None else "", "entry_market_high": round(e_hi, 4) if e_hi is not None else "",
            "close_date": close_date.date().isoformat() if pd.notna(close_date) else "", "exit_reason": exit_reason,
            "exit_price": round(exit_price, 4) if exit_price is not None else "",
            "return_pct": round(ret, 2) if ret is not None else "",
            "holding_days": (close_date - start).days if pd.notna(close_date) else "",
            "last_reported_return": rl["return_reported"], "last_table_price": rl["current_price"],
            "adds": int(((ev["action"] == "add") & (ev["date"] > start) & (ev["date"] <= end)).sum()),
            "reduces": int(((ev["action"] == "reduce") & (ev["date"] > start) & (ev["date"] <= end)).sum()),
            "notes": "; ".join(notes),
        })

    with (D / "trades.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    # Every printed current price next to the market close on the table's date.
    checks = []
    for r in snap.itertuples():
        isin = r.lkey if not str(r.lkey).startswith("TICKER:") else ""
        L = listing.get((r.lkey, r.cur_label))
        sym = L["symbol"] if L else ""
        if not sym or pd.isna(r.current_price):
            continue
        h = hist_l(L)
        if h.empty:
            continue
        day = tdate[r.issue]
        mkt = close_on(h, day)
        if mkt is None:
            continue
        his = r.current_price / prices.split_factor(sym, day.date().isoformat())
        checks.append({"issue": r.issue, "table_date": day.date().isoformat(), "date_stated": bool(isinstance(r.as_of, str)),
                       "side": r.side, "name": clean_name(r.name), "isin": isin, "symbol": sym, "currency": L["currency"],
                       "printed_price": r.current_price, "market_close": round(mkt, 4), "listing": L["how"],
                       "note": fx_note.get((sym, L["currency"]), ""),
                       "diff_pct": round((his / mkt - 1) * 100, 2) if mkt else ""})
    chk = pd.DataFrame(checks)
    if len(chk):
        chk["table_date"] = pd.to_datetime(chk["table_date"])
        chk["ratio"] = 1 + chk["diff_pct"] / 100
        verdict = []
        for r in chk.itertuples():
            if abs(r.diff_pct) <= 3:
                verdict.append("matches (within 3%)")
                continue
            near = chk[(chk["symbol"] == r.symbol) & (chk.index != r.Index)
                       & ((chk["table_date"] - r.table_date).abs() <= pd.Timedelta(days=95))]
            if len(near) and (near["diff_pct"].abs() <= 3).mean() >= 0.5:
                verdict.append("differs, while the months around it match")
            elif len(near) and (abs(near["ratio"] / r.ratio - 1) <= 0.05).mean() >= 0.5:
                verdict.append("differs by the same ratio in the months around it (listing, currency or adjustment)")
            else:
                verdict.append("differs (no neighbouring months to compare)")
        chk["verdict"] = verdict
        chk["table_date"] = chk["table_date"].dt.date
        chk = chk.drop(columns=["ratio"])
    chk.to_csv(D / "snapshot_checks.csv", index=False)
    print(f"{len(rows)} trades, {len(checks)} price checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
