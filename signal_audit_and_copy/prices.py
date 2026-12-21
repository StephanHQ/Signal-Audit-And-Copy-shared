"""Daily prices from Yahoo Finance, cached on disk, for checking what a signal provider reports.

Yahoo answers only clients that look like a browser, which yfinance does through curl_cffi. On this Mac
curl_cffi's own name lookup fails now and then ("Could not resolve host"), so the addresses are looked up with
the system resolver first and handed to curl. Prices are cached in data/prices/ (git-ignored):
    symbols.json        ISIN -> chosen Yahoo symbol, with the candidates Yahoo offered
    <SYMBOL>.csv        daily Open, High, Low, Close (split-adjusted, not dividend-adjusted) and Adj Close
    <SYMBOL>.splits.csv split ratios, to put a historical price on today's share basis
"""
from __future__ import annotations

import json
import socket
import time
import warnings
from pathlib import Path

import pandas as pd

warnings.filterwarnings("ignore", message=".*inplace keyword.*")  # pandas 3 notices about yfinance's own code
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/prices"
HOSTS = ["query1.finance.yahoo.com", "query2.finance.yahoo.com", "fc.yahoo.com", "finance.yahoo.com",
         "guce.yahoo.com", "consent.yahoo.com"]

# Which Yahoo exchange codes trade in which currency, and the suffix of the main listing per ISIN country.
EXCHANGE_CURRENCY = {
    "NYQ": "USD", "NMS": "USD", "NGM": "USD", "NCM": "USD", "ASE": "USD", "PCX": "USD", "BTS": "USD", "PNK": "USD",
    "OQB": "USD", "OQX": "USD", "OEM": "USD", "NAS": "USD", "NYS": "USD",
    "GER": "EUR", "FRA": "EUR", "BER": "EUR", "MUN": "EUR", "STU": "EUR", "DUS": "EUR", "HAM": "EUR", "HAN": "EUR",
    "PAR": "EUR", "AMS": "EUR", "MIL": "EUR", "MCE": "EUR", "BRU": "EUR", "VIE": "EUR", "HEL": "EUR", "LIS": "EUR",
    "ISE": "EUR", "EBS": "CHF", "LSE": "GBp", "IOB": "USD", "TOR": "CAD", "VAN": "CAD", "CNQ": "CAD",
    "HKG": "HKD", "ASX": "AUD", "STO": "SEK", "OSL": "NOK", "CPH": "DKK", "WSE": "PLN", "JPX": "JPY", "TYO": "JPY",
    "PRA": "CZK", "SES": "SGD", "KSC": "KRW", "TAI": "TWD", "SHH": "CNY", "SHZ": "CNY", "NZE": "NZD", "JNB": "ZAc",
}
HOME_SUFFIX = {"DE": ".DE", "FR": ".PA", "NL": ".AS", "IT": ".MI", "ES": ".MC", "BE": ".BR", "AT": ".VI", "FI": ".HE",
               "PT": ".LS", "IE": ".IR", "GB": ".L", "JE": ".L", "GG": ".L", "CH": ".SW", "CA": ".TO", "HK": ".HK",
               "KY": ".HK", "AU": ".AX", "SE": ".ST", "NO": ".OL", "DK": ".CO", "PL": ".WA", "JP": ".T", "CZ": ".PR"}
CURRENCY_ALIASES = {"GBP": "GBp", "GBX": "GBp", "€": "EUR", "$": "USD"}

_session = None
_yf_ready = False


def _yf():
    """yfinance, with its own small cache (time zones, cookie) kept on the SSD, not in ~/Library/Caches."""
    global _yf_ready
    import yfinance as yf
    if not _yf_ready:
        (CACHE / "yfinance-cache").mkdir(parents=True, exist_ok=True)
        yf.set_tz_cache_location(str(CACHE / "yfinance-cache"))
        _yf_ready = True
    return yf


def session():
    """A browser-like curl_cffi session whose Yahoo hosts were looked up by the system resolver."""
    global _session
    if _session is None:
        from curl_cffi import requests as creq
        from curl_cffi.const import CurlOpt
        resolved = []
        for host in HOSTS:
            for attempt in range(3):
                try:
                    resolved.append(f"{host}:443:{socket.getaddrinfo(host, 443, socket.AF_INET)[0][4][0]}")
                    break
                except OSError:
                    time.sleep(1 + attempt)
        _session = creq.Session(impersonate="chrome", curl_options={CurlOpt.RESOLVE: resolved})
    return _session


def _load_symbols() -> dict:
    path = CACHE / "symbols.json"
    return json.loads(path.read_text()) if path.exists() else {}


def _save_symbols(table: dict) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "symbols.json").write_text(json.dumps(table, indent=1, sort_keys=True))


def symbol_for_isin(isin: str, currency: str = "", ticker_hint: str = "", offline: bool = False) -> str | None:
    """The Yahoo symbol of an ISIN's listing, preferring the currency the provider quotes it in.

    Order of preference: a listing in that currency on the ISIN country's main exchange, any listing in that
    currency, the main exchange, the first result. The candidates are kept in symbols.json so a wrong choice
    can be corrected by hand ("override": "SYMBOL").
    """
    yf = _yf()
    table = _load_symbols()
    entry = table.get(isin)
    if entry and entry.get("override"):
        return entry["override"]
    if entry is None and offline:
        return None
    # An empty answer may have been Yahoo throttling: ask once more before giving up on the ISIN search.
    if entry is not None and not entry["candidates"] and not entry.get("retried") and not offline:
        entry = None
        retried = True
    else:
        retried = False
    if entry is None:
        quotes = []
        for attempt in range(3):
            try:
                quotes = yf.Search(isin, max_results=10, news_count=0, session=session()).quotes
                break
            except Exception:  # network trouble: wait and retry
                time.sleep(2 + 2 * attempt)
        entry = {"candidates": [[q.get("symbol"), q.get("exchange"), q.get("quoteType")] for q in quotes]}
        if retried:
            entry["retried"] = True
        table[isin] = entry
        _save_symbols(table)
        time.sleep(0.4)
    cands = [c for c in entry["candidates"] if c[0]]
    if not cands:
        # Last resort: the provider's own ticker on the ISIN country's main exchange, if Yahoo has prices for it.
        if entry.get("from_ticker") is not None:
            return entry["from_ticker"] or None
        guess = ""
        hint = ticker_hint.split(":")[-1].strip().upper() if ticker_hint else ""
        if hint and not offline:
            sym = hint + HOME_SUFFIX.get(isin[:2], "")
            if not history(sym).empty:
                guess = sym
        if not offline:
            entry["from_ticker"] = guess
            table[isin] = entry
            _save_symbols(table)
        return guess or None
    want = CURRENCY_ALIASES.get(currency, currency)
    home = HOME_SUFFIX.get(isin[:2], "")
    in_cur = [c for c in cands if EXCHANGE_CURRENCY.get(c[1]) == want] if want else []
    def is_home(c):
        return (c[0].endswith(home) if home else "." not in c[0])
    for group in ([c for c in in_cur if is_home(c)], in_cur, [c for c in cands if is_home(c)], cands):
        if ticker_hint:
            hinted = [c for c in group if c[0].split(".")[0].upper() == ticker_hint.upper()]
            if hinted:
                return hinted[0][0]
        if group:
            return group[0][0]
    return None


def history(symbol: str, start: str = "2019-06-01", refresh: bool = False, offline: bool = False,
            max_age_days: int | None = None) -> pd.DataFrame:
    """Daily prices of one symbol from `start` to today, from the cache when present.

    max_age_days: fetch again when the cached prices end more than that many days ago (to bring open positions
    up to date). If Yahoo then has nothing (a delisted share), the cached prices are kept.
    """
    yf = _yf()
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{symbol.replace('/', '_')}.csv"
    cached = pd.read_csv(path, index_col=0, parse_dates=True) if path.exists() else None
    if cached is not None and not refresh:
        fresh = cached.empty or max_age_days is None or \
            cached.index[-1] >= pd.Timestamp.today().normalize() - pd.Timedelta(days=max_age_days)
        if fresh or offline:
            return cached
    if offline:
        return pd.DataFrame()
    frame, answered = pd.DataFrame(), False
    for attempt in range(3):
        try:
            t = yf.Ticker(symbol, session=session())
            frame = t.history(start=start, interval="1d", auto_adjust=False, actions=True)
            answered = True
            remember_currency(symbol, (t.history_metadata or {}).get("currency", "") or "")
            break
        except Exception:
            time.sleep(2 + 2 * attempt)
    if frame.empty:
        if cached is not None:  # a refresh that found nothing: keep what we had
            return cached
        if answered:  # Yahoo answered and has nothing: remember that, so the symbol is not asked again
            pd.DataFrame(columns=["Open", "High", "Low", "Close", "Adj Close", "Volume"]).to_csv(path)
        return pd.DataFrame()
    frame.index = frame.index.tz_localize(None).normalize()
    cols = [c for c in ["Open", "High", "Low", "Close", "Adj Close", "Volume"] if c in frame]
    frame[cols].to_csv(path)
    if "Stock Splits" in frame:
        frame.loc[frame["Stock Splits"] > 0, ["Stock Splits"]].to_csv(path.with_suffix(".splits.csv"))
    return frame[cols]


def search(query: str, offline: bool = False) -> list[list[str]]:
    """Yahoo's search for a name or ticker: [symbol, exchange, type] per result, cached in searches.json."""
    yf = _yf()
    path = CACHE / "searches.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    if table.get(query) or offline:  # an empty answer may have been throttling: asked again next time
        return table.get(query, [])
    quotes = None
    for attempt in range(3):
        try:
            quotes = yf.Search(query, max_results=8, news_count=0, session=session()).quotes
            break
        except Exception:
            time.sleep(2 + 2 * attempt)
    if quotes is None:
        return []
    table[query] = [[q.get("symbol"), q.get("exchange"), q.get("quoteType")] for q in quotes if q.get("symbol")]
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(table, indent=1, sort_keys=True))
    time.sleep(0.4)
    return table[query]


def candidates(isin: str) -> list[list[str]]:
    """The listings Yahoo's ISIN search offered (cached by symbol_for_isin)."""
    return [c for c in (_load_symbols().get(isin) or {}).get("candidates", []) if c[0]]


def split_factor(symbol: str, on: str) -> float:
    """How many of today's shares one share held on `on` became. Yahoo's prices are on today's basis, so a
    provider's historical price is divided by this before it is compared."""
    path = CACHE / f"{symbol.replace('/', '_')}.splits.csv"
    if not path.exists():
        return 1.0
    splits = pd.read_csv(path, index_col=0, parse_dates=True)["Stock Splits"]
    factor = 1.0
    for day, ratio in splits.items():
        if day > pd.Timestamp(on) and ratio > 0:
            factor *= ratio
    return factor


def remember_currency(symbol: str, cur: str) -> None:
    """Keep the currency a price download reported, so listing_currency need not ask Yahoo again."""
    if not cur:
        return
    path = CACHE / "currencies.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    if table.get(symbol) != cur:
        table[symbol] = cur
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(table, indent=1, sort_keys=True))


def listing_currency(symbol: str, offline: bool = False) -> str:
    """The currency Yahoo quotes a symbol in ('GBp' for pence), cached in data/prices/currencies.json."""
    yf = _yf()
    path = CACHE / "currencies.json"
    table = json.loads(path.read_text()) if path.exists() else {}
    if symbol not in table and offline:
        return ""
    if symbol not in table:
        cur = ""
        for attempt in range(3):
            try:
                t = yf.Ticker(symbol, session=session())
                t.history(period="5d", interval="1d")
                cur = (t.history_metadata or {}).get("currency", "") or ""
                break
            except Exception:
                time.sleep(2 + 2 * attempt)
        table[symbol] = cur
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(table, indent=1, sort_keys=True))
    return table[symbol]


def _unit(cur: str) -> tuple[str, float]:
    """Pence and cents quotes as (currency, factor): 'GBp' is 1/100 GBP."""
    cur = CURRENCY_ALIASES.get(cur, cur) if cur not in ("GBP",) else cur
    if cur in ("GBp", "GBX"):
        return "GBP", 0.01
    if cur in ("ZAc", "ZAC"):
        return "ZAR", 0.01
    if cur == "ILA":
        return "ILS", 0.01
    return cur, 1.0


def fx_series(from_cur: str, to_cur: str, offline: bool = False) -> pd.Series | None:
    """Daily factor that turns a price quoted in `from_cur` into `to_cur` (pence handled); None if unknown."""
    (a, fa), (b, fb) = _unit(from_cur), _unit(to_cur)
    if not a or not b:
        return None
    if a == b:
        return pd.Series(fa / fb, index=pd.DatetimeIndex([pd.Timestamp("1990-01-01")]))
    h = history(f"{a}{b}=X", start="2017-01-01", offline=offline, max_age_days=None if offline else 3)
    if h.empty:
        return None
    return h["Close"].astype(float) * fa / fb


def convert(frame: pd.DataFrame, from_cur: str, to_cur: str, offline: bool = False) -> pd.DataFrame | None:
    """A price frame converted from its listing currency into `to_cur` with each day's rate."""
    rate = fx_series(from_cur, to_cur, offline=offline)
    if rate is None:
        return None
    if len(rate) == 1:
        factor = float(rate.iloc[0])
        out = frame.copy()
        for c in ("Open", "High", "Low", "Close", "Adj Close"):
            if c in out:
                out[c] = out[c] * factor
        return out
    r = rate.reindex(frame.index.union(rate.index)).sort_index().ffill().reindex(frame.index)
    out = frame.copy()
    for c in ("Open", "High", "Low", "Close", "Adj Close"):
        if c in out:
            out[c] = out[c] * r
    return out
