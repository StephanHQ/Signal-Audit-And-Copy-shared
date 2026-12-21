import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sources/homm"))
import parse_updates as pu  # noqa: E402


def _actions(text):
    """(name, side, action) for every item the scanner reads in `text`."""
    return [(it.name, it.side_hint, pu.item_action(it)) for it in pu.scan_items(text)]


def _lesson(text):
    return pu.Lesson(key="k", lesson_id="", title="t", text=text, source_file="f", order=0, capture="")


def test_a_short_positionen_heading_keeps_the_stop_list_open():
    # 18.03.2020: 'Short-Positionen:' was read as an intro of no kind, and the eleven stops under it were lost.
    text = ("aufgrund der jüngsten massiven Kursverluste können wir in unserem TRP die Stoppkurse ab sofort wie folgt "
            "platzieren:\n\nShort-Positionen:\n\nAgeas (AGS): EUR 29,15\n\nGenerali (WKN 805312): EUR 10,95\n")
    assert _actions(text) == [("Ageas", "short", "stop_change"), ("Generali", "short", "stop_change")]


def test_a_bare_long_heading_sets_the_side():
    # 30.08.2023: 'Long' without a colon; the Euronav stop was booked as a short.
    text = ("Die folgenden Stoppkurse werden nachgezogen:\n\nShort:\n\nConsumer Portfolio Services (US2105021008)\n"
            "Stoppkurs 1 (Abbau um 50%): USD 8,75\n\nLong\n\nEuronav NV (BE0003816338)\nStoppkurs 1 (Abbau um 50%): EUR 15,50\n")
    assert [(a[1], a[2]) for a in _actions(text)] == [("short", "stop_change"), ("long", "stop_change")]


def test_half_of_the_position_is_a_reduction_not_a_close():
    # 02.12.2020: 'die Hälfte der Position wird glattgestellt' had come out as a close of the whole position.
    text = ("Folgende Position wird reduziert:\n\n"
            "Workhorse Group Inc. (Kürzel: WKHS): die Hälfte der Position wird glattgestellt, Kauflimit: billigst\n")
    assert _actions(text) == [("Workhorse Group Inc", "", "reduce")]
    text = "Folgende Position wird geschlossen:\n\nXYZ AG (Kürzel: XYZ): Schließung der restlichen Hälfte der Position\n"
    assert [a[2] for a in _actions(text)] == ["close"]


def test_a_line_that_says_its_own_action_is_read_after_prose():
    # 23.07.2021: the Evergrande halving came after a paragraph of prose and was not read.
    text = ("Bitte beachten Sie folgende Änderungen im TRP:\n\nShort:\n\n"
            "Gaotu Techedu Inc. (Kürzel: GOTU): die Hälfte der Position wird glattgestellt; Kauflimit: USD 5,00\n\n"
            "Unsere Short-Position in GOTU hat unser Kursziel von 5,00 USD erreicht.\n"
            "Einem Bloomberg-Bericht zufolge erwägen chinesische Behörden etwas.\n"
            "Damit geht einher, dass den Unternehmen nicht mehr gestattet ist, Kapital zu beschaffen.\n"
            "Noch steht nicht fest, ob diese Maßnahmen überhaupt durchgeführt werden.\n"
            "Und noch ein Satz.\n"
            "China Evergrande Group (Kürzel: 3333): die Hälfte der Position wird glattgestellt; Kauflimit HKD 7,75\n")
    assert [(a[0], a[2]) for a in _actions(text)] == [("Gaotu Techedu Inc", "reduce"), ("China Evergrande Group", "reduce")]


def test_a_closing_list_ends_at_the_next_intro_even_without_an_item():
    # 07.02.2024: 'VIX-Future mini' (no identifier) was the only item, and the stop list after it was read as closes
    # of AbbVie, GSK, Pershing Square and Kraft Heinz.
    text = ("Die folgenden Positionen werden geschlossen:\nVIX-Future mini\n\n"
            "Die folgenden Stoppkurse werden nachgezogen:\nLong\nAbbVie Inc. (ISIN: US00287Y1091): USD 148,60\n"
            "GSK plc (ISIN: GB00BN7SWP63): GBp 1490,00\n")
    assert pu.closing_lists(_lesson(text), []) == []


def test_a_company_is_no_prefix_of_a_fund():
    # 'HSBC Holding' (a short in 2020) took the ISIN of the HSBC Hang Seng Tech UCITS ETF.
    inst = pu.Instruments()
    inst.learn({"isin": "IE00BMWXKN31", "name": "HSBC Hang Seng Tech UCITS ETF"})
    inst.learn({"isin": "IE00BSKRK281", "name": "iShares € Corp. Bonds BBB-BB UCITS ETF"})
    assert inst.resolve({"name": "HSBC Holding"}) == ("", "")
    # A fund named short still finds its fund: 'Corp.' (corporate bonds) is no company word.
    assert inst.resolve({"name": "iShares € Corp. Bonds BBB"}) == ("IE00BSKRK281", "name prefix")
