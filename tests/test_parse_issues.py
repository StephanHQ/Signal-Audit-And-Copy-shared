import sys
from pathlib import Path

import pymupdf as fitz

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sources/homm"))
from parse_issues import best_pair, clean_words, de_number, isin_ok, parse_issue, table_pages  # noqa: E402

COLUMNS = [(30, "Unternehmen"), (170, "ISIN/"), (250, "Aktueller"), (330, "Einstand"), (400, "Kauflimit"),
           (470, "Kursziel"), (540, "Rendite"), (610, "Stopps**")]


def _table_page(doc, heading, rows):
    """A landscape page laid out like his position tables: an optional heading, the column headings, the rows."""
    page = doc.new_page(width=842, height=595)
    if heading:
        page.insert_text((30, 50), heading, fontsize=10)
    for x, t in COLUMNS:
        page.insert_text((x, 80), t, fontsize=7)
    for n, cells in enumerate(rows):
        for (x, _), t in zip(COLUMNS, cells):
            page.insert_text((x, 110 + 20 * n), t, fontsize=7)


def test_a_table_page_without_its_own_heading_is_read(tmp_path):
    # Jul 2025: the long table runs over a second page that starts with the column headings, not with
    # "Long-Positionen" (Samsung, Disney, gold and silver sit on it); a later page with ISINs is no table.
    doc = fitz.open()
    doc.new_page(width=842, height=595).insert_text((30, 50), "Editorial", fontsize=10)
    _table_page(doc, "Aktuelle Long-Positionen", [
        ["Altria", "US02209S1033", "69,39 USD", "48,81 USD", "-", "80,00 USD", "42,16%", "55 USD"],
        ["BAT", "GB0002875804", "3528,00 GBp", "2515,01 GBp", "-", "4000,00 GBp", "40,28%", "3000 GBp"]])
    _table_page(doc, "", [
        ["Samsung", "KR7005930003", "61400,00 KRW", "54200,00 KRW", "56300 KRW", "85000,00 KRW", "13,28%", "55000 KRW"],
        ["Thermo Fisher", "US8835561023", "426,17 USD", "421,82 USD", "434,00 USD", "600,00 USD", "1,03%", "341 USD"]])
    doc.new_page(width=842, height=595).insert_text((30, 50), "Termine", fontsize=10)
    _table_page(doc, "", [["Altria", "US02209S1033", "1,00 USD", "2,00 USD", "-", "-", "5,00%", "-"],
                          ["BAT", "GB0002875804", "1,00 GBp", "2,00 GBp", "-", "-", "5,00%", "-"]])
    path = tmp_path / "BB_2025-07.pdf"
    doc.save(path)

    assert table_pages(fitz.open(path)) == [1, 2]
    rows = {r["name"]: r for r in parse_issue(path)}
    assert set(rows) == {"Altria", "BAT", "Samsung", "Thermo Fisher"}
    assert rows["Samsung"]["side"] == "long" and (rows["Samsung"]["current_price"], rows["Samsung"]["entry_price"]) == (61400.0, 54200.0)


def test_isin_check_digit():
    assert isin_ok("US02209S1033")       # Altria
    assert isin_ok("GB0002875804")       # British American Tobacco
    assert not isin_ok("US02209S1034")


def test_numbers_in_every_format_the_tables_use():
    assert de_number("1.234,50") == 1234.5
    assert de_number("69,39") == 69.39
    assert de_number("–5,02") == -5.02     # en dash as minus (2023 tables)
    assert de_number("4,228.00") == 4228.0  # English thousands (Takeda, 2024-07)
    assert de_number("42.3") == 42.3        # a stop written the English way


def test_overlaid_text_is_dropped_and_split_thousands_joined():
    w = lambda x0, t: (x0, 100.0, x0 + 3.5 * len(t), 108.0, t, 0, 0, 0)  # about 3.5 points per character
    words = [w(10, "338,27"), w(10.5, "338,27"), w(40, "1"), w(46, "944,00")]
    assert [x[4] for x in clean_words(words)] == ["338,27", "1.944,00"]


def test_the_price_pair_is_the_one_that_reproduces_the_printed_return():
    # Altria, Oct 2026: current 69.39, entry 48.81, limit -, return 42.16 %
    cur, ent, rep, calc, diff = best_pair([69.39, 48.81, 4.0], [42.16], "long")
    assert (cur, ent) == (69.39, 48.81) and diff < 0.06
    # Continental short: current 70.30, entry 73.00, limit 100.50, target 60.00, return 3.70 %
    cur, ent, rep, calc, diff = best_pair([70.30, 73.00, 100.50, 60.00], [3.70], "short")
    assert (cur, ent) == (70.30, 73.00) and diff < 0.06


def test_the_2020_layout_is_read_in_its_fixed_order(tmp_path):
    # 2020-10 and 2020-11: entry, currency, share count, current price, weight in %, stop, and the return printed
    # without a percent sign. The weight had been read as the return, and price pairs were guessed: E.ON 2020-11
    # came out as entry 9,36 and current 9,41, the other way round.
    doc = fitz.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((30, 50), "Long-Positionen", fontsize=10)
    heads = [(30, "Unternehmen"), (170, "ISIN"), (260, "Einstiegskurs"), (320, "W"), (345, "Stückzahl"),
             (400, "aktuell"), (450, "Anteil"), (500, "Stoppkurs"), (560, "Performance")]
    for x, t in heads:
        page.insert_text((x, 80), t, fontsize=7)
    rows = [("Altria Group Inc.", "US02209S1033", "35,63", "USD", "65", "37,31", "0,95%", "0,00", "-4,13"),
            ("E.ON SE", "DE000ENAG999", "9,41", "EUR", "128", "9,36", "0,55%", "0,00", "-0,57")]
    for n, cells in enumerate(rows):
        for (x, _), t in zip(heads, cells):
            page.insert_text((x, 110 + 20 * n), t, fontsize=7)
    path = tmp_path / "BB_2020-11.pdf"
    doc.save(path)
    got = {r["isin"]: (r["entry_price"], r["current_price"], r["return_reported"], r["match"]) for r in parse_issue(path)}
    assert got["US02209S1033"][:3] == (35.63, 37.31, -4.13)
    assert got["DE000ENAG999"] == (9.41, 9.36, -0.57, "exact")


def test_a_cusip_label_takes_the_code_beside_it_and_a_dash_is_no_identifier(tmp_path):
    # From 2025-04 the identifier column says 'CUSIP:' and the code stands to its right; physical platinum has '-'.
    doc = fitz.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((30, 50), "Long-Positionen", fontsize=10)
    heads = [(30, "Unternehmen"), (170, "ISIN/"), (330, "Aktueller"), (410, "Einstand"), (490, "Rendite")]
    for x, t in heads:
        page.insert_text((x, 80), t, fontsize=7)
    rows = [[(30, "Altria Group Inc."), (170, "US02209S1033"), (330, "41,42 USD"), (410, "35,63 USD"), (490, "16,25%")],
            [(30, "E.ON SE"), (170, "DE000ENAG999"), (330, "9,15 EUR"), (410, "9,41 EUR"), (490, "-2,76%")],
            [(30, "30 Year US-T Govt. Note"), (170, "CUSIP:"), (250, "912810TT5"), (330, "91,43 USD"), (410, "85,81 USD"), (490, "6,55%")],
            [(30, "Platin (physisch)"), (170, "-"), (330, "1128,93 USD"), (410, "1035,56 USD"), (490, "9,02%")]]
    for n, cells in enumerate(rows):
        for x, t in cells:
            page.insert_text((x, 110 + 20 * n), t, fontsize=7)
    path = tmp_path / "BB_2025-04.pdf"
    doc.save(path)
    got = {r["name"]: (r["isin"], r["ticker"], r["current_price"], r["entry_price"]) for r in parse_issue(path)}
    assert got["30 Year US-T Govt. Note"] == ("", "912810TT5", 91.43, 85.81)
    assert got["Platin (physisch)"] == ("", "", 1128.93, 1035.56)
