#!/usr/bin/env python3
"""Read the model portfolio ("Total-Return-Portfolio") out of every monthly Börsenbrief issue.

Usage (from the repository root):
    .venv/bin/python sources/homm/parse_issues.py            # every issue from 2020-07 on
    .venv/bin/python sources/homm/parse_issues.py 2026-10    # one issue, rows printed

Input:  data/homm/raw/ausgaben/BB_YYYY-MM.pdf (read only)
Output: data/homm/derived/portfolio_snapshots.csv, one row per position per issue.

How a row is read. The table layout changed many times (currency before or after the price, share counts and
weights in 2020, the ISIN on its own line from 2022), so the reader does not rely on column order:
- Words are taken with their position on the page. A row is a line with a printed percentage and at least two
  other numbers; words on nearby lines without numbers (a wrapped name, an ISIN on its own line) join the closest
  row. The identifier is the ISIN, or in the 2020 tables, where some rows carry only a ticker, that ticker.
- Side: the last "Long-Positionen" / "Short-Positionen" heading above the row (carried over from earlier pages).
- Prices: every number to the right of the ISIN. The pair (current, entry) is the one that reproduces the return
  printed in the row: long = current / entry - 1, short = 1 - current / entry. That doubles as a check of
  every row: "match" says whether a pair was found, and how closely (exact: within 0.06 points, close: 0.5).
- When no pair reproduces the printed return, the prices are taken from the columns under the headings
  "Aktueller Kurs" / "Kurs aktuell" and "Einstand" / "Einstiegskurs" (match = "columns"). The gap between the
  printed and the computed return is then a finding, not a reading error: in 2020 the returns of USD positions
  were printed in euros, for example.
Issues before 2020-07 list tickers or WKNs with share counts instead of ISINs; they are not read here.
"""
from __future__ import annotations

import csv
import re
import sys
from datetime import date, timedelta
from itertools import permutations
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[2]
ISSUES = ROOT / "data/homm/raw/ausgaben"
OUT = ROOT / "data/homm/derived/portfolio_snapshots.csv"
FIRST_ISSUE = "2020-07"

ISIN = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}\d$")
NUM = re.compile(r"^[-–]?\d{1,3}(?:\.\d{3})*(?:,\d+)?$|^[-–]?\d+(?:,\d+)?$|^[-–]?\d+\.\d+$|^\d{1,3}(?:,\d{3})+\.\d+$")
PCT = re.compile(r"^([-–]?\d+(?:\.\d{3})*(?:,\d+)?)\s*%\*?$")
CURRENCIES = {"EUR", "USD", "GBP", "GBp", "GBX", "CAD", "CHF", "AUD", "HKD", "JPY", "SEK", "NOK", "DKK", "SGD", "NZD", "PLN", "ZAR", "KRW", "CNY", "€", "$"}
MONTHS = {"januar": 1, "februar": 2, "märz": 3, "april": 4, "mai": 5, "juni": 6, "juli": 7, "august": 8,
          "september": 9, "oktober": 10, "november": 11, "dezember": 12}
FIELDS = ["issue", "as_of", "as_of_note", "page", "side", "name", "isin", "ticker", "currency", "current_price", "entry_price",
          "return_reported", "return_calc", "match", "numbers"]


def isin_ok(code: str) -> bool:
    """ISO 6166 check digit (Luhn over the letters as numbers)."""
    digits = "".join(str(int(c, 36)) for c in code[:-1])
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 == 0 else 1)
        total += n // 10 + n % 10
    return (10 - total % 10) % 10 == int(code[-1])


def de_number(s: str) -> float | None:
    s = s.replace("–", "-").replace("%", "").replace("*", "").strip()
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+\.\d+", s):
        return float(s.replace(",", ""))  # English thousands, "4,228.00"
    if re.fullmatch(r"-?\d+\.\d+", s) and "," not in s and len(s.split(".")[1]) != 3:
        return float(s)  # a stop written the English way, "42.3"
    s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def clean_words(ws: list) -> list:
    """Drop text printed twice on top of itself (Aug 2025) and join numbers split at a space ("1 944,00")."""
    out = []
    for w in ws:
        if any(o[4] == w[4] and abs(o[0] - w[0]) < 2 and abs(o[1] - w[1]) < 2 for o in out):
            continue
        out.append(w)
    joined = []
    for w in out:
        if joined:
            p = joined[-1]
            if (re.fullmatch(r"[-–]?\d{1,3}", p[4]) and re.fullmatch(r"\d{3}(?:,\d+)?", w[4])
                    and 0 <= w[0] - p[2] < 6 and abs(w[1] - p[1]) < 3):
                joined[-1] = (p[0], p[1], w[2], w[3], p[4] + "." + w[4], *p[5:])
                continue
        joined.append(w)
    return joined


def as_of(doc: fitz.Document, issue: str) -> str:
    """The time the table's prices are from, e.g. 'Alle Angaben vom 07. Oktober 22:00 Uhr' or 'Stand: 07.07.2020,
    22:00 Uhr'. Empty when the issue doesn't say. Table pages are searched first: an issue can also date other
    sections (2020-07 names 07.07. for the table and 02.07. for a review)."""
    first = table_pages(doc)
    pages = first + [i for i in range(len(doc)) if i not in first]
    named = re.compile(r"Angaben vom\s+(\d{1,2})\.\s*([A-Za-zäÄ]+)\s*(\d{4})?\D{0,6}(\d{1,2}[:.]\d{2})?")
    numeric = re.compile(r"(?:Stand:?|Angaben vom)\s*(\d{1,2})\.(\d{1,2})\.(\d{4})\s*[,–-]?\s*(\d{1,2}(?::\d{2})?)?\s*(?:Uhr)?")
    for i in pages:
        text = re.sub(r"\s+", " ", doc[i].get_text())
        m = numeric.search(text)
        if m:
            d, mo, y, t = m.groups()
            t = (t or "")
            t = t if ":" in t or not t else t + ":00"
            return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}" + (f" {t}" if t else "")
        m = named.search(text)
        if m and m.group(2).lower() in MONTHS:
            year, month = int(issue[:4]), MONTHS[m.group(2).lower()]
            if m.group(3):
                year = int(m.group(3))
            elif month > int(issue[5:7]) + 1:  # "Alle Angaben vom 28. Dezember" in the January issue
                year -= 1
            t = (m.group(4) or "").replace(".", ":")
            return f"{year:04d}-{month:02d}-{int(m.group(1)):02d}" + (f" {t}" if t else "")
    return ""


def table_pages(doc: fitz.Document) -> list[int]:
    """The pages of the position tables: a page with a "Long-Positionen" / "Short-Positionen" heading, and a page
    right after a table page that carries on the table with only the column headings (from 2023-02 to 2024-02 and
    from 2025-01 to 2026-06 the long table, and some short tables, run over a page without a heading of its own)."""
    keep = []
    for i, page in enumerate(doc):
        text = page.get_text()
        if len(re.findall(r"\b[A-Z]{2}[A-Z0-9]{9}\d\b", text)) < 2 or "%" not in text:
            continue
        if re.search(r"(Long|Short)-Positionen", text):
            keep.append(i)
        elif keep and keep[-1] == i - 1 and re.search(r"Einstand|Einstiegskurs|Kaufkurs", text):
            keep.append(i)
    return keep


def best_pair(prices: list[float], pcts: list[float], side: str):
    """Find (current, entry, reported) where the computed return matches a printed percentage."""
    best = None
    for (i, cur), (j, ent) in permutations(enumerate(prices), 2):
        if ent <= 0 or cur <= 0:
            continue
        calc = (cur / ent - 1) * 100 if side == "long" else (1 - cur / ent) * 100
        for k, rep in enumerate(pcts):
            diff = abs(calc - rep)
            # Prefer the closest match; on a tie prefer the last percentage (the return column) and early prices.
            key = (round(diff, 2), -k, i + j)
            if best is None or key < best[0]:
                best = (key, cur, ent, rep, calc, diff)
    if best is None:
        return None
    return best[1:]


def parse_issue(path: Path) -> list[dict]:
    issue = path.stem[3:10]
    doc = fitz.open(path)
    stamp, stamp_note = as_of(doc, issue), ""
    if stamp:
        issue_start = date(int(issue[:4]), int(issue[5:7]), 1)
        stated = date.fromisoformat(stamp[:10])
        # A stamp copied over from an earlier issue (2023-10 says 08.08.2023) is no date for this table.
        if not (issue_start - timedelta(days=20) <= stated <= issue_start + timedelta(days=27)):
            stamp, stamp_note = "", f"the issue says {stamp}, outside its month"
    else:
        stamp_note = "the issue states no date"
    rows, side = [], ""
    for p in table_pages(doc):
        page = doc[p]
        words = page.get_text("words")  # x0, y0, x1, y1, word, block, line, word_no
        yc = lambda w: (w[1] + w[3]) / 2
        xc = lambda w: (w[0] + w[2]) / 2
        heads = sorted((w[1], "long" if w[4].startswith("Long") else "short") for w in words
                       if re.fullmatch(r"(Long|Short)-Positionen", w[4]))
        isin_words = [w for w in words if ISIN.match(w[4]) and isin_ok(w[4])]
        id_x = sorted(xc(w) for w in isin_words)[len(isin_words) // 2] if isin_words else None
        in_id_col = lambda w: id_x is not None and abs(xc(w) - id_x) <= 40

        # Lines: words whose vertical centres lie within 3 points of each other.
        lines = []
        for w in sorted(words, key=yc):
            if lines and abs(yc(w) - lines[-1]["y"]) <= 3:
                lines[-1]["words"].append(w)
            else:
                lines.append({"y": yc(w), "words": [w]})

        def is_pct(ws, i):
            t = ws[i][4]
            return bool(PCT.match(t)) or (t == "%" and i > 0 and NUM.match(ws[i - 1][4]))

        # A row of the table is a line with a printed percentage and at least two other numbers.
        anchors = []
        for ln in lines:
            ws = sorted(ln["words"], key=lambda w: w[0])
            nums = [w for i, w in enumerate(ws) if NUM.match(w[4]) and not in_id_col(w)
                    and not (i + 1 < len(ws) and ws[i + 1][4] == "%")]
            if any(is_pct(ws, i) for i in range(len(ws))) and len(nums) >= 2 and ws[0][0] < (id_x or 1e9):
                anchors.append(ln)
        if not anchors:
            continue
        anchor_ids = {id(a) for a in anchors}
        groups = {k: list(a["words"]) for k, a in enumerate(anchors)}
        for ln in lines:
            if id(ln) in anchor_ids:
                continue
            k = min(range(len(anchors)), key=lambda k: abs(anchors[k]["y"] - ln["y"]))
            if abs(anchors[k]["y"] - ln["y"]) <= 14 and ln["y"] > anchors[0]["y"] - 25:
                groups[k] += ln["words"]

        # Column headings above the first row, for rows whose printed return no price pair reproduces.
        # (In 2020 the heading "Einstiegskurs, Währung" sits at the foot of the page, so the whole page is searched.)
        # "Kurs aktuell" (2020) is two words; the second sits over the price column, so "aktuell" or
        # "Aktueller" wins over a lone "Kurs" (the heading from Dec 2020 to Jan 2022).
        head_x, kurs_x = {}, None
        for w in words:
            if re.fullmatch(r"Aktueller|aktuell", w[4]):
                head_x.setdefault("current", xc(w))
            elif w[4] == "Kurs" and kurs_x is None:
                kurs_x = xc(w)
            elif re.match(r"Einstand|Einstiegskurs|Kaufkurs", w[4]):
                head_x.setdefault("entry", xc(w))
        if "current" not in head_x and kurs_x is not None:
            head_x["current"] = kurs_x
        # The 2020 layout with share counts and weights ("Stückzahl", "Anteil").
        weight_col = any(w[4] == "Anteil" for w in words) and any(w[4].startswith("Stückzahl") for w in words)

        for k, a in enumerate(anchors):
            row_side = side
            for y, s_ in heads:
                if y < a["y"]:
                    row_side = s_
            ws = groups[k]
            isins_here = sorted([w for w in ws if ISIN.match(w[4]) and isin_ok(w[4])], key=lambda w: abs(yc(w) - a["y"]))
            ident = isins_here[0] if isins_here else next((w for w in a["words"] if in_id_col(w)), None)
            if ident is not None:
                cut_left, cut_right = ident[0] + 2, ident[2] - 2
            else:
                first_num = min((w[0] for w in a["words"] if NUM.match(w[4])), default=0)
                cut_left = cut_right = first_num
            left = " ".join(w[4] for w in sorted([w for w in ws if w[2] <= cut_left and w is not ident], key=lambda w: (round(yc(w)), w[0])))
            right = sorted([w for w in ws if w[0] >= cut_right and w is not ident and not ISIN.match(w[4])], key=lambda w: w[0])
            right = clean_words(right)
            ident_text = ident[4] if ident is not None else ""
            if re.fullmatch(r"[A-Za-z]+:", ident_text) and right and re.fullmatch(r"\d{3}[0-9A-Z]{5}\d", right[0][4]):
                # From 2025-04 the identifier column holds the label 'CUSIP:' and the code stands to its right.
                ident_text, right = right[0][4], right[1:]
            if re.fullmatch(r"[-–—]+", ident_text):
                ident_text = ""  # '-' (physical platinum): no identifier, the name stands for the instrument
            tokens = [w[4] for w in right]
            xs = [xc(w) for w in right]
            prices, pcts, placed, currency = [], [], [], ""
            for t_i, t in enumerate(tokens):
                before_pct = t_i + 1 < len(tokens) and tokens[t_i + 1] == "%"
                if PCT.match(t):
                    pcts.append(de_number(PCT.match(t).group(1)))
                elif t == "%":
                    continue
                elif NUM.match(t) and before_pct:
                    pcts.append(de_number(t))
                elif NUM.match(t):
                    v = de_number(t)
                    if v is not None:
                        prices.append(v)
                        placed.append((v, xs[t_i]))
                elif t in CURRENCIES and not currency:
                    currency = {"€": "EUR", "$": "USD"}.get(t, t)
            pcts = [v for v in pcts if v is not None]
            if weight_col and pcts and prices and tokens and NUM.match(tokens[-1]):
                # 2020-10 and 2020-11: the one percentage is the weight ("Anteil"), and the return is the row's last
                # number, printed without a percent sign: "99,38 USD 43 95,59 1,20% 79,00 -8,45".
                pcts = [prices.pop()]
                placed.pop()
            found = best_pair(prices, pcts, row_side) if row_side else None
            match, cur, ent, calc = "none", None, None, None
            rep = pcts[-1] if pcts else None
            if weight_col and len(prices) == 4 and row_side and prices[0] > 0 and prices[2] > 0:
                # The 2020 layout prints entry, currency, share count, current price and stop in a fixed order, so
                # no pair is guessed: a guessed pair can reproduce a return printed in euros by chance (Altria
                # 2020-11 came out as entry 37,31 and current 35,63, the other way round).
                ent, cur = prices[0], prices[2]
                calc = (cur / ent - 1) * 100 if row_side == "long" else (1 - cur / ent) * 100
                diff = abs(calc - rep) if rep is not None else float("inf")
                match = "exact" if diff <= 0.06 else "close" if diff <= 0.5 else "columns"
            elif found and found[4] <= 0.5:
                cur, ent, rep, calc, diff = found
                match = "exact" if diff <= 0.06 else "close"
            elif {"current", "entry"} <= head_x.keys() and placed and row_side:
                near = lambda x0: min(placed, key=lambda vx: abs(vx[1] - x0))
                (cur, cx), (ent, ex) = near(head_x["current"]), near(head_x["entry"])
                if cx != ex and abs(cx - head_x["current"]) < 60 and abs(ex - head_x["entry"]) < 60 and ent > 0:
                    calc = (cur / ent - 1) * 100 if row_side == "long" else (1 - cur / ent) * 100
                    match = "columns"
                else:
                    cur = ent = None
            rows.append({
                "issue": issue, "as_of": stamp, "as_of_note": stamp_note, "page": p + 1, "side": row_side,
                "name": re.sub(r"\s+", " ", left).strip(),
                "isin": ident_text if ISIN.match(ident_text) else "", "ticker": "" if ISIN.match(ident_text) else ident_text,
                "currency": currency,
                "current_price": cur if cur is not None else "", "entry_price": ent if ent is not None else "",
                "return_reported": rep if rep is not None else "",
                "return_calc": round(calc, 2) if calc is not None else "", "match": match,
                "numbers": " ".join(tokens),
            })
        if heads:
            side = heads[-1][1]
    return rows


def main(argv: list[str]) -> int:
    only = argv[1] if len(argv) > 1 else None
    paths = sorted(p for p in ISSUES.glob("BB_20??-??.pdf") if p.stem[3:10] >= FIRST_ISSUE)
    if only:
        paths = [p for p in paths if p.stem[3:10] == only]
    all_rows = []
    for path in paths:
        rows = parse_issue(path)
        all_rows += rows
        n = len(rows)
        bad = sum(r["match"] == "none" for r in rows)
        cols = sum(r["match"] == "columns" for r in rows)
        print(f"{path.stem}: {n} rows, {sum(r['side'] == 'long' for r in rows)} long, {sum(r['side'] == 'short' for r in rows)} short, {cols} by columns, {bad} unread")
    if only:
        for r in all_rows:
            print(r["side"][:1], (r["isin"] or r["ticker"]).ljust(12), r["name"][:34].ljust(34), r["currency"], r["current_price"], r["entry_price"], r["return_reported"], r["match"], "|", r["numbers"][:70])
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(all_rows)
    print(f"wrote {len(all_rows)} rows to {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
