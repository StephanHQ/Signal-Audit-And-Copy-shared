import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sources/homm"))
from build_trades import clean_name, name_key  # noqa: E402


def test_clean_name_strips_category_and_footnotes():
    assert clean_name("Pair Trade Alibaba Group Holding Ltd") == "Alibaba Group Holding Ltd"
    assert clean_name("Wachstumswert Alibaba Group Holding Ltd.") == "Alibaba Group Holding Ltd."
    assert clean_name("Alibaba Group4") == "Alibaba Group"
    assert clean_name("Alibaba Group Holding Ltd¹") == "Alibaba Group Holding Ltd"
    assert clean_name("3M Company") == "3M Company"


def test_pair_trade_no_longer_shares_a_key_with_other_pair_trades():
    # Before: every "Pair Trade ..." row had the key "pair trade" and took one ETF's ISIN.
    assert name_key("Pair Trade Alibaba Group Holding Ltd") == name_key("Alibaba Group4") == "alibaba"
    assert name_key("Pair Trade iShares NASDAQ 100 ETF") != name_key("Pair Trade Alibaba Group Holding Ltd")


def test_first_stop_hit_uses_the_stop_in_force_each_day():
    import pandas as pd
    from build_trades import first_stop_hit
    days = pd.to_datetime(["2026-10-12", "2026-10-13", "2026-10-14", "2026-10-15"])
    h = pd.DataFrame({"Open": [100, 100, 100, 95], "High": [101, 106, 101, 96], "Low": [94, 99, 99, 90],
                      "Close": [100, 100, 100, 92]}, index=days)
    stops = pd.DataFrame({"date": [pd.Timestamp("2026-10-01"), pd.Timestamp("2026-10-13 10:00")], "stop_price": [90.0, 98.0]})
    same = lambda d: 1.0  # noqa: E731
    # Long: the low of 94 on the 12th stays above the stop then in force (90); the stop raised to 98 on the 13th
    # counts from the 14th (low 99); on the 15th the price opens at 95, below it: out at the open.
    assert first_stop_hit(h, stops, "long", same, pd.Timestamp("2026-10-11")) == (pd.Timestamp("2026-10-15"), 95.0)
    # Short with a stop of 105: the high of 106 on the 13th crosses it; it opened below, so out at the stop.
    assert first_stop_hit(h, stops.assign(stop_price=105.0), "short", same, pd.Timestamp("2026-10-11")) == (pd.Timestamp("2026-10-13"), 105.0)
    # No stop known before a day: no hit, whatever the price does.
    assert first_stop_hit(h, stops.iloc[0:0], "long", same, pd.Timestamp("2026-10-11")) is None


def test_a_fixed_ratio_counts_only_when_his_prices_moved(monkeypatch, tmp_path):
    # 2023-07 to 2023-10: a T-Bill printed at 98.28 every month under the ISIN of a euro corporate bond fund (his
    # slip). The fund's price barely moved either, so the ratio 0.86 looked steady; it proves nothing. A share
    # whose printed prices did move keeps an odd fixed ratio (Faurecia, adjusted history: 1.1166).
    import pandas as pd
    import build_trades as bt
    monkeypatch.setattr(bt, "D", tmp_path)  # listings.csv goes to the test's own folder
    monkeypatch.setattr(bt.prices, "split_factor", lambda sym, day: 1.0)
    monkeypatch.setattr(bt.prices, "candidates", lambda isin: [])
    monkeypatch.setattr(bt.prices, "search", lambda name, offline=False: [])
    monkeypatch.setattr(bt.prices, "listing_currency", lambda sym, offline=False: "EUR")
    issues = ["2023-07", "2023-08", "2023-09", "2023-10"]
    tdate = {i: pd.Timestamp(f"{i}-07") for i in issues}
    days = pd.bdate_range("2023-06-01", "2023-11-30")
    fund = pd.DataFrame({"Close": [114.5 + (k % 5) * 0.2 for k in range(len(days))]}, index=days)
    share = pd.DataFrame({"Close": [30 + k * 0.08 for k in range(len(days))]}, index=days)
    market = {"IEAC.L": fund, "EO.PA": share}
    rows = [("IE00B3F81R35", "USD", "Cashsubstitut 17-Week US T-Bill", i, 98.28) for i in issues]
    rows += [("FR0000121147", "EUR", "Faurecia", i, round(float(share["Close"].asof(tdate[i])) * 1.1166, 2)) for i in issues]
    snap = pd.DataFrame(rows, columns=["lkey", "cur_label", "name", "issue", "current_price"]).assign(ticker=None)
    chosen = bt.resolve_listings(snap, {"IE00B3F81R35": "IEAC.L", "FR0000121147": "EO.PA"},
                                 lambda sym, cur="": market.get(sym, pd.DataFrame()), tdate)
    assert chosen[("IE00B3F81R35", "USD")]["symbol"] == ""
    assert chosen[("FR0000121147", "EUR")]["symbol"] == "EO.PA"
    assert abs(chosen[("FR0000121147", "EUR")]["scale"] - 1.1166) < 0.001


def test_a_stop_he_takes_away_no_longer_counts():
    import pandas as pd
    from build_trades import first_stop_hit, stop_events
    days = pd.to_datetime(["2024-10-14", "2024-10-15"])
    h = pd.DataFrame({"Open": [100, 95], "High": [101, 96], "Low": [99, 88], "Close": [100, 90]}, index=days)
    ev = pd.DataFrame({"date": pd.to_datetime(["2024-09-02", "2024-10-01"]), "action": ["open", "stop_change"],
                       "stop_price": [90.0, float("nan")], "stop_note": ["", "kein Stoppkurs"]})
    stops = stop_events(ev, pd.Timestamp("2024-08-01"), None, entry=None)
    assert len(stops) == 2 and pd.isna(stops["stop_price"].iloc[-1])
    # The low of 88 on the 15th would cross the stop of 90, but he took it away on 1 October.
    assert first_stop_hit(h, stops, "long", lambda d: 1.0, pd.Timestamp("2024-10-13")) is None
    # Without the removal the stop is hit at 90.
    assert first_stop_hit(h, stops.iloc[:1], "long", lambda d: 1.0, pd.Timestamp("2024-10-13")) == (pd.Timestamp("2024-10-15"), 90.0)


def test_a_stop_at_the_entry_is_the_entry_price():
    import pandas as pd
    from build_trades import stop_events
    # 24.03.2023, Deutsche Bank: 'Stoppkurs 1: Einstiegskurs', the stop moved to the entry.
    ev = pd.DataFrame({"date": [pd.Timestamp("2023-03-24")], "action": ["stop_change"], "stop_price": [float("nan")],
                       "stop_note": ["Einstiegskurs; Stoppkurs 2; entfällt"]})
    assert stop_events(ev, pd.Timestamp("2023-01-01"), None, entry=9.85)["stop_price"].tolist() == [9.85]


def test_a_close_he_reports_afterwards_uses_his_date_and_price():
    import pandas as pd
    from build_trades import close_by_update
    days = pd.to_datetime(["2021-01-12", "2021-02-01"])
    h = pd.DataFrame({"Close": [23.5, 135.0]}, index=days)
    # 01.02.2021: 'Daraufhin wurde die gesamte Position am 12.01.2021 mit USD 2,32 ausgestoppt' (AMC, prices x10 since).
    stated = pd.DataFrame({"date": [pd.Timestamp("2021-02-01")], "time_stated": ["2021-01-12"], "price_stated": [2.32]})
    day, price, reason = close_by_update(stated, h, lambda d: 0.1, "closed by update", True)
    assert day == pd.Timestamp("2021-01-12") and round(price, 6) == 23.2 and "he reports" in reason
    # Without a stated fill: the close of the update's day.
    plain = stated.assign(time_stated=float("nan"), price_stated=float("nan"))
    assert close_by_update(plain, h, lambda d: 0.1, "closed by update", True) == (pd.Timestamp("2021-02-01"), 135.0, "closed by update")


def test_the_basis_needs_a_clear_steady_gap():
    from build_trades import basis_factor
    # Continental 2024-10 and 2024-11: Yahoo's closes before the Sep 2025 spin-off are about 0.78 of the real ones.
    assert round(basis_factor([1.2513, 1.3098]), 4) == 1.2806
    # Two tables 2 % and 8 % off (Dufry 2020): noise, not a basis.
    assert basis_factor([1.0219, 1.0766]) == 1.0
    # Three tables steadily 4.5 % off: a basis.
    assert basis_factor([1.04, 1.05, 1.045]) == 1.045
    assert basis_factor([1.3]) == 1.0
