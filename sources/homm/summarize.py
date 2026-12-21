#!/usr/bin/env python3
"""Write data/homm/derived/track_record.md from trades.csv, snapshot_checks.csv and reported_performance.csv, and
the track record section of README.md (the part between its track-record markers: the performance and every trade).

Usage: .venv/bin/python -I sources/homm/summarize.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data/homm/derived"
README = ROOT / "README.md"
START, END = "<!-- track-record:start", "<!-- track-record:end -->"
ENDED = {"stop hit (computed from prices)": "stop hit",
         "closed by update": "closed by update",
         "left the table; no update, no stop crossing found (price on the next table's date)": "left the table, no reason given",
         "left the table; no market data": "left the table, no market data",
         "still open (latest market close)": "still open",
         "closed by update after the latest table": "closed by update (after the last table)",
         "stop hit after the latest table (computed from prices)": "stop hit (after the last table)",
         "closed by update (stopped out on the day and at the price he reports)": "stopped out, as he reports"}
STATED = "closed by update (stopped out on the day and at the price he reports)"
AFTER = ("closed by update after the latest table", "stop hit after the latest table (computed from prices)")


def pct(x, digits=1):
    return f"{x:.{digits}f}%" if pd.notna(x) else "-"


def table(frame: pd.DataFrame) -> str:
    cols = list(frame.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in frame.itertuples(index=False):
        out.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v)) else str(v) for v in row) + " |")
    return "\n".join(out)


def stats(g: pd.DataFrame) -> dict:
    r = g["return_pct"].dropna()
    return {"trades": len(g), "with a return": len(r), "won": pct((r > 0).mean() * 100 if len(r) else None, 0),
            "mean": pct(r.mean()), "median": pct(r.median()), "best": pct(r.max()), "worst": pct(r.min())}


def price(v) -> str:
    if pd.isna(v):
        return "–"
    return f"{v:,.2f}" if abs(v) >= 1 else f"{v:.4f}"


def signed(v) -> str:
    return "–" if pd.isna(v) else f"{v:+.1f}%"


def exit_on_entry_basis(g: pd.DataFrame) -> pd.Series:
    """The exit price on the share basis of his entry price. Market prices are on today's basis, so after a later
    split or spin-off they differ from his; the return already allows for that, so entry and return give it back."""
    sign = g["side"].map({"long": 1, "short": -1})
    return g["entry_avg_reported"] * (1 + sign * g["return_pct"] / 100)


def put_in_readme(section: str, readme: Path = README) -> bool:
    """Replace what stands between the README's track-record markers. False, and no change, without the markers."""
    text = readme.read_text(encoding="utf-8")
    a, b = text.find(START), text.find(END)
    if a < 0 or b < a:
        return False
    head = text.index("-->", a) + 3
    new = text[:head] + "\n" + section.strip("\n") + "\n" + text[b:]
    if new != text:
        readme.write_text(new, encoding="utf-8")
    return True


def trade_lists(t: pd.DataFrame) -> list[str]:
    """Every trade, open ones first: the README's two folded lists."""
    t = t.assign(start=t["open_date"].fillna(t["first_table"].astype(str) + "-01"),
                 opened=t["open_date"].fillna(t["first_table"].astype(str) + " (table)"),
                 shown=exit_on_entry_basis(t).fillna(t["exit_price"]))
    moved = (t["exit_price"] / t["shown"] - 1).abs() > 0.005
    t["instrument"] = t["name"].str.replace("|", "/", regex=False) + moved.map({True: " ¹", False: ""})
    note = ("¹ A share split or spin-off after the trade: the price is shown on the basis of his entry price. "
            "trades.csv keeps the market's price on today's basis.")
    out = []
    for status, title in (("open", "Open trades"), ("closed", "Closed trades")):
        g = t[t["status"] == status]
        g = g.sort_values(["start"] if status == "open" else ["close_date", "start"], ascending=False)
        cols = {"Opened": g["opened"], "Closed": g["close_date"], "Side": g["side"], "Instrument": g["instrument"],
                "Currency": g["currency"], "Entry": g["entry_avg_reported"].map(price),
                "Latest price" if status == "open" else "Exit": g["shown"].map(price),
                "Return": g["return_pct"].map(signed), "How it ended": g["exit_reason"].map(ENDED)}
        if status == "open":
            cols.pop("Closed"), cols.pop("How it ended")
        out += ["<details>", f"<summary>{title} ({len(g)})</summary>", "", table(pd.DataFrame(cols)), ""]
        if moved[g.index].any():
            out += [note, ""]
        out += ["</details>", ""]
    return out


def readme_section(t, c, rep, closed, open_, perf: list[dict], last_update: str = "the last update read") -> str:
    ad = c["diff_pct"].abs()
    entry = t["entry_check"].value_counts()
    ends = t["exit_reason"].value_counts()
    inside, outside = entry.get("inside the day's range", 0), entry.get("outside the day's range", 0)
    lines = ["## Track record: Florian Homm's Börsenbrief", "",
             f"His monthly tables from {t['first_table'].min()} to {t['last_table'].max()}, checked against market "
             f"prices up to {open_['close_date'].dropna().max()}: {len(t)} trades ({(t['side'] == 'long').sum()} long, "
             f"{(t['side'] == 'short').sum()} short), {len(closed)} closed and {len(open_)} still open. Returns are per "
             "trade, from his own entry price (averaged when he added to a position) to the exit, in the currency of "
             "his table, before costs, dividends, fees and position sizes: they are not a portfolio return. The whole "
             "report is in [track_record.md](data/homm/derived/track_record.md), every trade with all its columns in "
             "[trades.csv](data/homm/derived/trades.csv).", "",
             table(pd.DataFrame(perf + [{"group": "still open (latest price)", **stats(open_)}])), ""]
    own = rep[rep["basis"].astype(str).str.startswith("newsletter")].tail(1) if len(rep) else rep
    if len(own):
        o = own.iloc[0]
        lines.append(f"- **His own figures:** the last overall result he printed for the newsletter is "
                     f"{o['figure_pct']:+.0f}% ({o['basis'].replace('newsletter', '').strip() or 'as printed'}, "
                     f"{o['period']}, issue {o['issue']}). It starts before the tables checked here "
                     f"({t['first_table'].min()}), so it is not the result of these trades alone.")
    lines += [f"- **His printed prices:** {pct((ad <= 3).mean() * 100)} of {len(c):,} are within 3% of the market "
              f"close on the table's date ({pct((ad <= 1).mean() * 100)} within 1%).",
              f"- **His entry prices:** {inside} lie inside the market's range on the day he announced them, {outside} "
              f"outside; {len(t) - inside - outside} could not be checked (no date, no market data, or averaged).",
              f"- **How trades ended:** {ends.get('stop hit (computed from prices)', 0)} at a stop the market crossed, "
              f"{ends.get('closed by update', 0) + ends.get(STATED, 0)} with a closing update, "
              f"{ends.get(next(k for k in ENDED if k.startswith('left the table; no update')), 0)} left the table "
              f"without either (priced on the next table's date), {ends.get('left the table; no market data', 0)} left "
              f"without market data, and {ends.get(AFTER[0], 0) + ends.get(AFTER[1], 0)} after his last table (next "
              f"point).",
              f"- **Since his last table ({t['last_table'].max()}):** {ends.get(AFTER[0], 0) + ends.get(AFTER[1], 0)} of "
              f"its positions have ended, {ends.get(AFTER[0], 0)} with his closing update and {ends.get(AFTER[1], 0)} at "
              f"a stop he had set, crossed by the market. His updates after {last_update} are not read yet, so those "
              f"stops are not confirmed by him. {len(open_)} positions are still open.", "",
              "In the lists below, an opening date like \"2026-07 (table)\" means no opening update was found: it is "
              "the month of the first table that lists the trade. Newest first.", ""]
    return "\n".join(lines + trade_lists(t))


def main():
    t = pd.read_csv(D / "trades.csv")
    c = pd.read_csv(D / "snapshot_checks.csv")
    rep = pd.read_csv(D / "reported_performance.csv") if (D / "reported_performance.csv").exists() else pd.DataFrame()
    closed, open_ = t[t["status"] == "closed"], t[t["status"] == "open"]
    lines = ["# Homm Long & Short Börsenbrief: track record, checked against market prices", "",
             f"Tables read: {t['first_table'].min()} to {t['last_table'].max()}. "
             f"{len(t)} trades ({(t['side'] == 'long').sum()} long, {(t['side'] == 'short').sum()} short): "
             f"{len(closed)} closed, {len(open_)} still open in the latest table.", "",
             "Returns are per trade, from the newsletter's own (averaged) entry price to the exit, in the currency "
             "of its table, before costs, dividends, fees and position sizes. They are not a portfolio return.", ""]

    lines += ["## What the newsletter reports itself", ""]
    if len(rep):
        lines += [table(rep[["issue", "period", "figure_pct", "basis"]]), "",
                  "After January 2021 the issues show the overall result only as a chart (a picture, read off here); the "
                  "monthly tables give each position's own return. That is what is checked below.", ""]

    c = c.assign(ad=c["diff_pct"].abs())
    stated = c[c["date_stated"]]
    lone = c[c["verdict"].str.startswith("differs, while")].sort_values("ad", ascending=False)
    lst = pd.read_csv(D / "listings.csv")
    kind = lst["how"].str.replace(r" \(.*", "", regex=True).str.replace(r"x [\d.e+-]+", "x a fixed ratio", regex=True)
    kind = kind.str.replace(r"the table says \S+, its prices are in \S+", "a wrong unit or currency in the table", regex=True)
    by_kind = lst.assign(kind=kind).groupby("kind")["rows"].agg(["count", "sum"]).sort_values("sum", ascending=False)
    lines += ["## Which listing stands for each instrument", "",
              "Before any check, every instrument (per currency its table names) gets the market listing whose prices "
              "match the ones he prints: the ISIN's own listing first, then its other listings, then one found by "
              "name, then a corrected unit or currency, then a fixed ratio (an ADR for 5 shares). An instrument no "
              "listing matches gets no market prices, so no wrong listing can make up a return. Details per "
              "instrument: listings.csv.", "",
              table(by_kind.reset_index().rename(columns={"kind": "listing", "count": "instruments", "sum": "table rows"})), ""]

    lines += ["## Check 1: the prices printed in the monthly tables", "",
              f"Every \"current price\" a table prints, next to the market close on the table's date: {len(c)} rows "
              f"({len(stated)} from tables that state their date; the others are dated the 8th of their month).", "",
              f"- within 1% of the market close: {pct((c['ad'] <= 1).mean() * 100)} "
              f"(tables that state their date: {pct((stated['ad'] <= 1).mean() * 100)})",
              f"- within 3%: {pct((c['ad'] <= 3).mean() * 100)} (dated tables: {pct((stated['ad'] <= 3).mean() * 100)})", "",
              table(c["verdict"].value_counts().rename_axis("verdict").reset_index(name="rows")), "",
              "A difference that repeats by the same ratio over several months comes from the data, not the newsletter: "
              "another listing of the same company, a currency the table does not name, or old prices Yahoo rewrote "
              "after a spin-off. A difference in one month while the months around it match is worth a look; most "
              "are a few percent and fit a table taken a day before or after its stated date. The largest:", "",
              table(lone.head(8)[["issue", "name", "printed_price", "market_close", "diff_pct"]]), ""]

    lines += ["## Check 2: entry prices", "",
              "The newsletter's entry price against the market's low-high range on the day the opening update "
              "went out and the next trading day (1% slack for rounding).", "",
              table(t["entry_check"].value_counts().rename_axis("result").reset_index(name="trades")), ""]

    lines += ["## Check 3: how trades ended", "", table(t["exit_reason"].value_counts().rename_axis("exit").reset_index(name="trades")), ""]

    lines += ["## Returns of closed trades", ""]
    rows = [{"group": "all closed", **stats(closed)}]
    for side in ("long", "short"):
        rows.append({"group": side, **stats(closed[closed["side"] == side])})
    closed_y = closed.assign(year=closed["close_date"].astype(str).str[:4])
    for y, g in closed_y.groupby("year"):
        if y and y != "nan":
            rows.append({"group": f"closed in {y}", **stats(g)})
    reliable = closed[closed["exit_reason"].isin(["closed by update", STATED, "stop hit (computed from prices)", *AFTER])]
    rows.append({"group": "exit known (update or stop)", **stats(reliable)})
    lines += [table(pd.DataFrame(rows)), ""]
    lines += ["## Open trades (in the latest table, not ended since)", "", table(pd.DataFrame([{"group": "open", **stats(open_)}])), ""]
    best = closed.dropna(subset=["return_pct"]).sort_values("return_pct")
    # The exit on the basis of his entry price: a market price on today's basis (after a reverse split, say) next to
    # his entry would not show the return the row gives.
    best = best.assign(exit_on_entry_basis=exit_on_entry_basis(best).round(4))
    lines += ["## Largest winners and losers (closed)", "",
              table(pd.concat([best.tail(5)[::-1], best.head(5)])[["side", "name", "open_date", "close_date", "entry_avg_reported", "exit_on_entry_basis", "return_pct", "exit_reason"]]), ""]
    (D / "track_record.md").write_text("\n".join(lines))
    print("\n".join(lines))
    last_update = pd.read_csv(D / "events.csv")["update_date"].max()
    if put_in_readme(readme_section(t, c, rep, closed, open_, rows, last_update)):
        print("\nREADME.md: track record section written")
    else:
        print("\nREADME.md has no track-record markers; left as it is")


if __name__ == "__main__":
    main()
