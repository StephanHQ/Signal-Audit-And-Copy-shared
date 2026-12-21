#!/usr/bin/env python3
"""Turn the e-mail updates of Florian Homm's "Long & Short Börsenbrief" into a table of trade events.

Usage (from the repository root):

    .venv/bin/python sources/homm/parse_updates.py                 # default inputs, see below
    .venv/bin/python sources/homm/parse_updates.py a.json b.json   # explicit lesson files

Inputs
    Lesson JSON files: {"lessons": [row, ...]} or a bare list of rows, each row with at least
    category, name and text (lesson_id where the capture has it). Only rows of the category
    "Börsenbrief Updates" are used. When a lesson appears in several files the later file wins;
    a row with a lesson_id beats one without. Default inputs: data/homm/raw/updates/BBU_lessons*.json
    and data/homm/new_updates/*.json (where later captures can be dropped without touching the
    read-only backup).

    sources/homm/manual_events.csv   events read by hand (prose), plus "drop" rows that remove a
                                     parsed event the reading showed to be wrong.
    sources/homm/aliases.csv         names the text uses for an instrument whose ISIN is known.
    sources/homm/review_notes.csv    notes for events_review.md (why an update has no event, ...).

Outputs (data/homm/derived/)
    events.csv          one row per event, in date and text order.
    events_review.md    counts, unmatched closes, open questions, reliability caveats.

The parser is deterministic: the same inputs give the same rows and ids. It never invents a price:
a field is empty when the text does not give it. "price_stated" is only filled from manual rows,
where the text states an executed price.
"""
from __future__ import annotations

import argparse
import csv
import glob
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
UPDATES_CATEGORY = "Börsenbrief Updates"
DEFAULT_INPUT_GLOBS = [
    "data/homm/raw/updates/BBU_lessons*.json",
    # Captures by capture.js (A-F are already in BBU_lessons.json; G and later are new lessons).
    "data/homm/raw/updates/erfassungen/BBU_capture_*.json",
    "data/homm/new_updates/*.json",
]
OUT_DIR = ROOT / "data/homm/derived"
MANUAL_CSV = HERE / "manual_events.csv"
ALIASES_CSV = HERE / "aliases.csv"
NOTES_CSV = HERE / "review_notes.csv"

ACTIONS = ["open", "add", "reduce", "close", "stop_change", "limit_change", "target_change", "cancel", "other"]

EVENT_COLUMNS = [
    "event_id", "update_date", "update_title", "lesson_id", "lesson_key", "time_stated",
    "action", "side", "name", "isin", "isin_source", "isin_raw", "wkn", "ticker", "exchange", "currency",
    "limit_price", "limit_note", "target_price", "stop_price", "stop2_price", "stop_note",
    "quote_price", "size_note", "category", "pair_or_basket", "price_stated",
    "source", "rule", "evidence", "note",
]
# Columns of manual_events.csv. "op" is "add" (default) or "drop" (remove a parsed event of this
# lesson with the same action and instrument, because the reading showed it to be wrong).
MANUAL_COLUMNS = [
    "op", "lesson_id", "update_title", "update_date", "time_stated", "action", "side", "name", "isin",
    "ticker", "exchange", "currency", "limit_price", "limit_note", "target_price", "stop_price",
    "stop2_price", "stop_note", "size_note", "category", "pair_or_basket", "price_stated",
    "evidence", "note",
]

# Words that mark an update as closing something (used for the review and the tests).
CLOSING_WORDS = re.compile(
    r"schlie(?:ß|ss)|geschlossen|glattstell|glattgestellt|glattzustellen|verkaufen|verkauft|veräußer|"
    r"eindeck|eingedeckt|ausgestoppt|reduzier|hälfte|hälftig|halbiert|gewinnmitnahme|gewinne mit|"
    r"aufgelöst|auflösung|auflösen|abstock|abgebaut|abbau(?!\s+(?:um|rest))|aussteig|ausgestiegen|trennen uns",
    re.I,
)


# ----------------------------------------------------------------------------------------------
# Small helpers: numbers, currencies, identifiers
# ----------------------------------------------------------------------------------------------

def nfkc(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "")
    return text.replace(" ", " ").replace("​", "").replace("\t", " ")


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", nfkc(text)).strip()


def isin_ok(code: str) -> bool:
    """ISO 6166 check: two letters, nine alphanumerics, one check digit (Luhn over the digits)."""
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", code or ""):
        return False
    digits = "".join(str(int(c, 36)) for c in code[:-1])
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return (10 - total % 10) % 10 == int(code[-1])


CURRENCY_WORDS = {
    "USD": "USD", "US$": "USD", "US": "USD", "$": "USD", "EUR": "EUR", "EURO": "EUR", "€": "EUR",
    "GBP": "GBP", "GBX": "GBp", "GBp": "GBp", "PENCE": "GBp", "HKD": "HKD", "CHF": "CHF", "SEK": "SEK",
    "NOK": "NOK", "DKK": "DKK", "PLN": "PLN", "CAD": "CAD", "AUD": "AUD", "JPY": "JPY", "KRW": "KRW",
    "CNY": "CNY", "SGD": "SGD", "ZAR": "ZAR", "BRL": "BRL", "MXN": "MXN", "TWD": "TWD", "INR": "INR",
    "NZD": "NZD", "PENCE": "GBp", "ILS": "ILS", "TRY": "TRY", "CZK": "CZK", "HUF": "HUF", "IDR": "IDR", "THB": "THB",
}
_CUR = r"(?:US\$|USD|EUR|Euro|EURO|€|\$|GBP|GBp|GBX|[Pp]ence|HKD|CHF|SEK|NOK|DKK|PLN|CAD|AUD|JPY|KRW|CNY|SGD|ZAR|BRL|MXN|TWD|INR|NZD|ILS|TRY|CZK|HUF|IDR|THB|US(?=\s?\d))"
_NUM = r"(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)"
PRICE_RE = re.compile(
    rf"(?:(?P<c1>{_CUR})\s?(?P<n1>{_NUM})(?![\d,.]*\s?%)|(?P<n2>{_NUM})\s?(?P<c2>{_CUR})(?![A-Za-z])|(?<![\d,.-])(?P<n3>{_NUM})(?![\d,.]*\s?%))"
)
MARKET_ORDER_RE = re.compile(r"\b(billigst|bestens|market|keine[nr]?|ohne|offen)\b", re.I)


def de_number(text: str) -> str:
    """German number text -> plain decimal string ("1.234,50" -> "1234.50")."""
    return text.replace(".", "").replace(",", ".")


def parse_price(value: str) -> tuple[str, str, str]:
    """Return (price, currency, note) from a field value such as "USD 12,30", "12,30 EUR" or "bestens".

    Only the first price is taken. A value without a number gives the word as note (billigst, keinen ...).
    """
    value = re.sub(r"(\d),\s+(\d{2})(?!\d)", r"\1,\2", squash(value))
    m = PRICE_RE.search(value)
    if not m or not re.search(r"\d", m.group(0)):
        word = MARKET_ORDER_RE.search(value)
        return "", "", (word.group(1).lower() if word else value[:60])
    num = m.group("n1") or m.group("n2") or m.group("n3")
    cur = m.group("c1") or m.group("c2") or ""
    if not cur:  # currency may follow after other words ("220,00EUR" is covered by the regex)
        after = re.match(rf"\s*({_CUR})", value[m.end():])
        if after:
            cur = after.group(1)
    cur = CURRENCY_WORDS.get(cur, CURRENCY_WORDS.get(cur.upper(), cur.upper())) if cur else ""
    note = ""
    rest = (value[: m.start()] + " " + value[m.end():]).strip(" :;,.-–()")
    if rest and not re.fullmatch(rf"{_CUR}?", rest):
        note = rest[:80]
    return de_number(num), cur, note


ISIN_IN_TEXT = re.compile(r"\b([A-Z]{2}[A-Z0-9]{9}[0-9])\b")


def classify_id(token: str) -> tuple[str, str]:
    """Guess what an identifier in parentheses is: ('isin'|'wkn'|'ticker', value)."""
    t = squash(token)
    if re.match(r"(ISIN|WKN|Kürzel|Ticker|CUSIP)\b", t, re.I):
        t = t.split(";")[0]  # '(ISIN: US06746P6218; Börse: BATS)': the identifier, not the exchange
    t = re.sub(r"^(ISIN|WKN|Börsenkürzel|Kürzel+|Ticker|Symbol|CUSIP)\b\s*:?\s*", lambda m: m.group(1) + " ", t, flags=re.I)
    label = ""
    m = re.match(r"^(ISIN|WKN|Börsenkürzel|Kürzel+|Ticker|Symbol|CUSIP)\s+(.*)$", t, re.I)
    if m:
        label, t = m.group(1).lower(), m.group(2).strip()
        if label.startswith("kürzel") or label == "börsenkürzel":
            label = "kürzel"
    t = t.strip(" .:;")
    if not t or (not label and re.fullmatch(r"[a-zäöüß .-]+", t)):
        return ("", "")  # '(neu)', '(physisch)': a note, not an identifier
    compact = t.replace(" ", "")
    if label == "isin" or re.fullmatch(r"[A-Z]{2}[A-Z0-9]{8,10}", compact):
        return ("isin", compact)
    if label == "wkn":
        return ("wkn", compact)
    if label in ("kürzel", "ticker", "symbol"):
        return ("ticker", t)
    if label == "cusip":
        return ("cusip", compact)
    if re.fullmatch(r"\d{6}", compact) or re.fullmatch(r"(?=.*\d)[A-Z0-9]{6}", compact):
        return ("wkn", compact)
    return ("ticker", t)


# ----------------------------------------------------------------------------------------------
# Lessons: loading, dating, normalising
# ----------------------------------------------------------------------------------------------

@dataclass
class Lesson:
    key: str
    lesson_id: str
    title: str
    text: str            # normalised text (NFKC, no tabs/nbsp, trailing spaces stripped)
    source_file: str
    order: int           # position inside its file (newest first in the backup)
    capture: str
    date: date | None = None
    date_note: str = ""
    file_index: int = 0


def lesson_key(lesson_id: str, title: str) -> str:
    if lesson_id:
        return lesson_id
    return "t" + hashlib.sha1(squash(title).encode("utf-8")).hexdigest()[:8]


def normalise_text(text: str) -> str:
    text = nfkc(text)
    lines = [re.sub(r" {2,}", " ", line).strip() for line in text.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def read_rows(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data.get("lessons", []) if isinstance(data, dict) else data
    return [r for r in rows if isinstance(r, dict)]


def load_lessons(paths: list[Path]) -> list[Lesson]:
    by_title: dict[str, Lesson] = {}
    by_id: dict[str, Lesson] = {}
    for file_index, path in enumerate(paths):
        for order, r in enumerate(read_rows(path)):
            if r.get("category", UPDATES_CATEGORY) != UPDATES_CATEGORY:
                continue
            title = squash(r.get("name", ""))
            if not title:
                continue
            lid = str(r.get("lesson_id") or "").strip()
            if lid in ("None", "nan"):
                lid = ""
            if "list_position" in r:
                try:
                    order = int(r["list_position"])
                except (TypeError, ValueError):
                    pass
            lesson = Lesson(
                key=lesson_key(lid, title), lesson_id=lid, title=title, text=normalise_text(r.get("text") or ""),
                source_file=path.name, order=order, capture=str(r.get("source") or ""), file_index=file_index,
            )
            # The same lesson: same lesson_id, or same title when one of the two rows has no id.
            old = by_id.get(lid) if lid else None
            if old is None:
                old = by_title.get(title)
                if old is not None and old.lesson_id and lid and old.lesson_id != lid:
                    old = None  # two different lessons with the same title: keep both
            if old is not None:
                if old.lesson_id and not lid:
                    continue  # the careful capture (with id) wins over a capture without id
                by_title.pop(old.title, None)
                if old.lesson_id:
                    by_id.pop(old.lesson_id, None)
            by_title[title] = lesson
            if lid:
                by_id[lid] = lesson
    lessons = list({id(v): v for v in list(by_title.values()) + list(by_id.values())}.values())
    assign_dates(lessons)
    lessons.sort(key=lambda l: (l.date or date.min, l.file_index, -l.order))
    return lessons


TITLE_DATE = re.compile(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})?(?!\d)")
TEXT_DATE = re.compile(r"UPDATE\s*-\s*(\d{1,2})\.(\d{1,2})\.(\d{4}|\d{2})(?!\d)")


def _year(y: str) -> int:
    n = int(y)
    return n + 2000 if n < 100 else n


def assign_dates(lessons: list[Lesson]) -> None:
    """Date from the title; a title without year takes it from the text or from its neighbours."""
    pending = []
    for l in lessons:
        m = TITLE_DATE.search(l.title)
        t = TEXT_DATE.search(l.text[:400])
        text_date = None
        if t:
            try:
                text_date = date(_year(t.group(3)), int(t.group(2)), int(t.group(1)))
            except ValueError:
                text_date = None
        if m and m.group(3):
            l.date = date(_year(m.group(3)), int(m.group(2)), int(m.group(1)))
            if text_date and text_date != l.date:
                l.date_note = f"text says {text_date.isoformat()}, title wins"
        elif m:
            day, month = int(m.group(1)), int(m.group(2))
            if text_date and (text_date.day, text_date.month) == (day, month):
                l.date = text_date
                l.date_note = "year from the text"
            else:
                pending.append((l, day, month))
                if text_date:
                    l.date_note = f"text says {text_date.isoformat()}, title day wins"
        else:
            l.date_note = "no date in the title"
    # Year from neighbours in the same file (the backup lists lessons newest first).
    by_file = defaultdict(list)
    for l in lessons:
        by_file[l.file_index].append(l)
    for l, day, month in pending:
        seq = sorted(by_file[l.file_index], key=lambda x: x.order)
        i = seq.index(l)
        newer = next((x.date for x in reversed(seq[:i]) if x.date), None)
        older = next((x.date for x in seq[i + 1:] if x.date), None)
        for year in sorted({d.year for d in (older, newer) if d}):
            try:
                cand = date(year, month, day)
            except ValueError:
                continue
            if (older is None or cand >= older) and (newer is None or cand <= newer):
                l.date = cand
                l.date_note = (l.date_note + "; " if l.date_note else "") + "year from neighbouring updates"
                break
        if l.date is None:
            l.date_note = (l.date_note + "; " if l.date_note else "") + "year not found"


# ----------------------------------------------------------------------------------------------
# Text structure: field lines, side headers, intro lines, blocks and list items
# ----------------------------------------------------------------------------------------------

_STOP_TAIL = r"(?:\s*\([^)]{0,60}\))?(?:\s*[-–]\s*für die (?:gesamte|restliche) Position)?"
FIELD_LABELS = [
    # (regex for the label, canonical field)
    (r"ISIN", "isin"),
    (r"WKN", "wkn"),
    (r"CUSIP", "cusip"),
    (r"Kürzel|Börsenkürzel|Ticker|Tickersymbol|Symbol", "ticker"),
    (r"Börsen?(?:platz)?|Handelsplatz", "exchange"),
    (r"Kurs aktuell|Aktueller Kurs|Kurs|Schlusskurs", "quote"),
    (r"Kauflimit|Verkaufslimit|Limit|Kauf-Limit|Verkaufs-Limit|Einstiegslimit|Neues Limit|Neues Kauflimit|Neues Verkaufslimit", "limit"),
    (r"Kursziel(?:\s*\(neu\))?|Zielkurs|Neues Kursziel", "target"),
    (r"(?:Stopp(?:-?[Kk]urs)?\s*2|2\.\s*Stopp(?:-?[Kk]urs)?)" + _STOP_TAIL, "stop2"),
    (r"(?:[Nn]euer\s+)?(?:1\.\s*)?Stopp(?:-?[Kk]urs)?(?:\s*1)?(?:\s*\(neu\))?" + _STOP_TAIL + r"|Stop-Loss|Stoploss", "stop"),
    (r"Kategorie", "category"),
    (r"Gewichtung|Depotanteil|Positionsgröße|Gewicht", "weight"),
    (r"Maturity|Laufzeit|Fälligkeit|Expiration(?: Date)?|Verfall(?:stag|sdatum)?", "maturity"),
    (r"Basispreis|Strike", "strike"),
    (r"Hebel|KO-Schwelle|Knock-Out-Schwelle", "leverage"),
]
FIELD_RE = re.compile(
    r"^(?P<label>" + "|".join(f"(?:{p})" for p, _ in FIELD_LABELS) + r")\s*:\s*(?P<value>.*)$", re.I
)
ID_FIELDS = {"isin", "wkn", "ticker", "cusip"}


LIMIT_NO_COLON = re.compile(rf"^(?P<label>Kauflimit|Verkaufslimit)\s+(?P<value>(?:{_CUR}|\d|billigst|bestens).*)$", re.I)


def field_of(line: str) -> tuple[str, str, str] | None:
    """('field', label, value) for a 'Label: value' line with a known label, else None."""
    m = FIELD_RE.match(line) or LIMIT_NO_COLON.match(line)
    if not m:
        return None
    label = m.group("label")
    for pat, canon in FIELD_LABELS:
        if re.fullmatch(pat, label, re.I):
            return canon, label, m.group("value").strip()
    return None


SIDE_HEADER = re.compile(
    r"^(?P<neu>neue\s+)?(?P<side>long|short|longs|shorts|kauf|leerverkauf|verkauf)"
    r"\s*(?:\((?P<paren>[^)]*)\))?\s*(?:\((?P<paren2>neu|kauf|leerverkauf|verkauf)\))?\s*:\s*(?P<name>.*)$",
    re.I,
)


def side_header(line: str) -> tuple[str, str, bool] | None:
    """('long'|'short', inline name, trade word) for 'Long:', 'Short: Name', 'Long (Kauf):', 'Kauf (Long):'.

    The third value is True when the header itself says buy, sell or new ('Long (Kauf):', 'Shorts (neu):').
    """
    bare = re.fullmatch(r"\s*(long|short)s?(?:[- ]?(?:positionen|position|seite))?\s*:?\s*", line, re.I)
    if bare:  # 'Long' on its own line, the colon left out; 'Short-Positionen:'; 'Long-Seite:'
        return bare.group(1).lower(), "", False
    m = SIDE_HEADER.match(line)
    if not m:
        return None
    words = " ".join(x for x in (m.group("side"), m.group("paren"), m.group("paren2")) if x).lower()
    if "short" in words or "leerverkauf" in words or words.startswith("verkauf"):
        side = "short"
    else:
        side = "long"
    trade = bool(m.group("neu") or re.search(r"kauf|neu", words))
    name = m.group("name").strip()
    if field_of(name):
        name = ""
    return side, name, trade


# Intro lines announce what the following lines do. Order matters: the first match wins, except
# that a line naming both "new" and "add" gives the mixed kind "open_or_add".
INTRO_KINDS = [
    ("cancel", r"streich|gestrichen|storn|order(?:s)? .*(?:lösch|aufheb)|nicht mehr gültig|ersatzlos"),
    ("stop", r"stopp|stop-loss|stoploss"),
    ("target", r"kursziel|zielkurs"),
    ("close", r"geschlossen|schließ|schliess|aufgelöst|auflös|glattgestellt|glattstell|verkäufe|gewinne mitgenommen|"
              r"gewinnmitnahme|eingedeckt|eindeck|ausgestoppt|veräußer|verkauft"),
    ("reduce", r"reduziert|reduzier|halbiert|abgebaut|abstock|verringert|verkleinert"),
    ("add", r"aufgestockt|aufstock|ausgebaut|ausbauen|erhöht|verdoppelt|nachgekauft|aufzustocken"),
    ("open", r"aufgenommen|aufnehmen|eröffne|initiier|neue (?:long|short)|neuen? position|kauf|leerverkauf|basket|pair|"
             r"gegenübergestellt|umgeschichtet|investier|engagier|ins musterportfolio|ins portfolio"),
    ("limit", r"limit"),
]


def intro_kind(line: str) -> str:
    """Kind of list an intro line announces, judged on its last sentence (the one before the colon).

    When the sentence names several kinds, the one named last (closest to the list) wins, except for
    the mixed pairs 'neu aufgenommen bzw. aufgestockt' (open_or_add) and 'reduziert bzw. aufgelöst'.
    """
    last = re.split(r"(?<=[.!?])\s+(?=[A-ZÄÖÜ])", line.strip())[-1]
    low = last.lower()
    hits = {}
    for k, pat in INTRO_KINDS:
        found = [m.start() for m in re.finditer(pat, low)]
        if found:
            hits[k] = max(found)
    if not hits:
        return ""
    mixed = re.search(r"beziehungsweise|bzw\.|oder|sowie|/", low)
    if "open" in hits and "add" in hits and (mixed or abs(hits["open"] - hits["add"]) < 40):
        return "open_or_add"
    if "reduce" in hits and "close" in hits and (mixed or abs(hits["reduce"] - hits["close"]) < 40):
        return "reduce_or_close"
    if "close" in hits and "open" in hits and re.search(r"erneut|wieder", low):
        return "open"
    return max(hits, key=lambda k: hits[k])


def side_from_text(line: str) -> str:
    low = line.lower()
    if re.search(r"\bshort|leerverkauf|\(verkauf\)", low) and not re.search(r"\blong", low):
        return "short"
    if re.search(r"\blong|\(kauf\)", low) and not re.search(r"\bshort", low):
        return "long"
    return ""


def is_intro(line: str) -> bool:
    """A line that announces a list: ends with ':' (not a field) or starts with 'Folgende ...' ('Der folgende
    Stoppkurs wird angepasst', 'Bei folgenden Positionen ...')."""
    if not line or field_of(line) or side_header(line):
        return False
    if len(line) > 400:
        return False
    if line.rstrip().endswith(":"):
        return True
    return bool(re.match(r"^(?:(?:die|der|den|das|bei)\s+)?folgende", line, re.I)) and len(line) < 200


def is_name_line(line: str) -> bool:
    """A line that only names an instrument and ends with a colon, its fields on the next lines:
    'Volkswagen AG (DE0007664005):', 'Novartis AG (ISIN: CH0012005267):', '52-Week US T-Bill:'."""
    s = line.rstrip()
    if not s.endswith(":") or len(s) > 120 or intro_kind(s):
        return False
    if HAS_ID.search(s):
        return True
    return len(s) <= 70 and not NAME_STOPWORDS.search(s) and not NOT_INSTRUMENT.match(s)


@dataclass
class Item:
    """One instrument in the text: a field block or a one-line list item."""
    kind: str                 # 'block' or 'line'
    start: int                # char offset in the lesson text
    end: int
    name: str
    side_hint: str
    section: str              # intro kind in force
    intro: str
    group: str                # basket/pair header in force
    fields: dict = field(default_factory=dict)   # canonical -> raw value (first one)
    labels: dict = field(default_factory=dict)   # canonical -> label as written
    extra: list = field(default_factory=list)    # free lines inside a block / rest of an item line
    pid: tuple = ("", "")     # identifier in parentheses for line items
    header: bool = False      # block introduced by a 'Long: Name' / 'Short: Name' header


ITEM_WITH_ID = re.compile(
    r"^(?P<name>[A-Za-zÀ-ÿ0-9&][^():;]{1,90}?)\s*\((?P<pid>[^()]{1,60})\)\s*"
    r"(?P<sep>\)?\.?\s*:|\.|,|;|[–-](?=\s))?\s*(?P<rest>.*)$"
)
# The same with brackets inside the name: 'Silber (1 Feinunze) physisch (ISIN: ...)', 'iShares MDAX UCITS ETF (DE)
# (ISIN: ...)'. The identifier must carry its label, or be an ISIN, so a note in brackets is not taken for one.
_LABELLED_ID = r"(?:ISIN|WKN|Kürzel|Ticker|CUSIP)\s*:?\s*[A-Za-z0-9.]{2,14}|[A-Z]{2}[A-Z0-9]{9}\d"
ITEM_WITH_LAST_ID = re.compile(
    rf"^(?P<name>[A-Za-zÀ-ÿ0-9&][^:;]{{1,110}}?)\s*\((?P<pid>{_LABELLED_ID})\s*\)\s*"
    r"(?P<sep>\)?\.?\s*:|\.|,|;|[–-](?=\s))?\s*(?P<rest>.*)$"
)
# A closing bracket left out: 'WisdomTree Sugar ETC (Kürzel: OD7R: EUR 5,72'.
ITEM_WITH_OPEN_ID = re.compile(
    rf"^(?P<name>[A-Za-zÀ-ÿ0-9&][^():;]{{1,90}}?)\s*\((?P<pid>{_LABELLED_ID})[A-Z]?\s*(?P<sep>[:;])\s*(?P<rest>.+)$"
)
ITEM_WITH_COLON = re.compile(r"^(?P<name>[A-Za-zÀ-ÿ0-9&][^():;]{1,90}?)\s*:\s*(?P<rest>.+)$")
# A line that names an instrument by an identifier: a list item, even when it cannot be read.
HAS_ID = re.compile(rf"\((?:{_LABELLED_ID})")
NAME_STOPWORDS = re.compile(
    r"\b(wir|unser\w*|stocken|nehmen|werden|wird|ist|sind|haben|hat|bleibt|bleiben|ziehen|setzen|halten|sehen|"
    r"desweiteren|daneben|zudem|außerdem|folgende\w*|bitte|beachten)\b",
    re.I,
)
NOT_INSTRUMENT = re.compile(
    r"^(anmerkung|hinweis|quelle|abbildung|wichtig|beachte|bitte|fazit|cash|liga|coronavirus|long|short|longs|shorts|"
    r"kategorie|update|stand|summe|gesamt|aktuelle gewichtung|ziel|risiko|chance|szenario|achtung|ps|p\.s|tipp|info|"
    r"neu|alt|vormals|grund|begründung|stoppkurs|stopp|kursziel|limit|kauflimit|verkaufslimit|depotanteil|gewichtung|"
    r"ihr|liebe|sehr geehrte|unser|unsere|wir|die|der|das|dies|diese|dieser|folgende|ab sofort|weitere)\b",
    re.I,
)
ITEM_REST_START = re.compile(
    rf"^(?:{_CUR}\s?{_NUM}|{_NUM}\s?{_CUR}|{_NUM}\b|position|reduzierung|reduktion|kompletter|komplette|vollständige|"
    r"glattstell|verkauf|kauf|weitere|aufstockung|halbierung|stopp|neuer stopp|limit|kauflimit|verkaufslimit|"
    r"schließung|auflösung|gesamte|um\s+\d|\d+\s?%|ab sofort|ohne|kein|pence\s?\d|halbiert|verdoppel|"
    r"schließen|schliessen|(?:für\s+)?die\s+hälfte|(?:wir\s+)?streichen\s+den\s+stopp)",
    re.I,
)


def parse_line_item(line: str) -> tuple[str, tuple, str] | None:
    """Split 'Name (ID): rest' or 'Name: rest' into (name, (id_kind, id), rest); None if not an item.

    The plain forms are tried first; then a name with brackets of its own, then an identifier whose closing
    bracket is missing. The first reading that passes every check wins."""
    if len(line) > 260 or field_of(line) or side_header(line):
        return None
    for rx in (ITEM_WITH_ID, ITEM_WITH_LAST_ID, ITEM_WITH_OPEN_ID, ITEM_WITH_COLON):
        m = rx.match(line)
        if m:
            got = _line_item(m, rx is not ITEM_WITH_COLON)
            if got:
                return got
    return None


def _line_item(m: re.Match, with_id: bool) -> tuple[str, tuple, str] | None:
    pid = m.group("pid") if with_id else ""
    name = m.group("name").strip(" .,-–")
    rest = (m.group("rest") or "").strip()
    if not name or NOT_INSTRUMENT.match(name) or NAME_STOPWORDS.search(name) or len(name.split()) > 12:
        return None
    # 'iShares', 'easyJet', 'gamigo AG' are fine; a sentence starting in lower case is not.
    if name[0].islower() and not re.search(r"[A-Z]", name.split()[0][1:]) and not re.search(r"\b[A-Z]{2,}\b", name):
        return None
    ident = classify_id(pid) if pid else ("", "")
    note = ""
    if pid and not ident[1]:
        if re.fullmatch(r"[a-zäöüß .-]+", pid.strip()):
            note = f"({pid.strip()})"  # '(neu)', '(physisch)'
        elif pid.strip().upper() != "WKN":
            return None
    if rest and not ITEM_REST_START.match(rest):
        return None
    if not rest and not (pid and ident[1]):
        return None
    if note:
        rest = f"{rest} {note}".strip()
    return name, ident, rest


TRADE_SECTIONS = {"open", "add", "close", "reduce", "open_or_add", "reduce_or_close", "cancel"}
STANDALONE_ACTION = re.compile(
    r"^(?:(?:für\s+)?die\s+hälfte|halbierung|halbiert|reduzierung|reduktion|kompletter|komplette|vollständige|"
    r"schließen|schliessen|schließung|auflösung|position wird|aufstockung|verdoppel)",
    re.I,
)
BLOCK_FREE_LINE = re.compile(
    r"^(glattstell|reduzierung|kompletter|vollständige|position wird|depotanteil|stopp|abbau|halbe|zunächst|pair|"
    r"pairtrade|neuer stopp|bisheriger stopp)",
    re.I,
)


def scan_items(text: str) -> list[Item]:
    """Walk the lines once, keeping the intro, side and basket in force, and collect items."""
    items: list[Item] = []
    lines = text.split("\n")
    offsets = []
    pos = 0
    for line in lines:
        offsets.append(pos)
        pos += len(line) + 1

    section, intro, side, group = "", "", "", ""
    list_open = False          # one-line items are read only in an unbroken list after an intro or header
    gap = 0                    # lines since the last item, intro or header: a list may go on after a few
    i = 0
    n = len(lines)

    def next_nonblank(j: int) -> int:
        while j < n and not lines[j].strip():
            j += 1
        return j

    while i < n:
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        gap += 1

        hdr = side_header(line)
        fld = field_of(line)

        # A block starts at a name line (or a 'Long: Name' header) followed by field lines.
        j = next_nonblank(i + 1)
        starts_block = False
        notes_in_block = []
        if hdr and hdr[1] and j < n and not field_of(lines[j].strip()):
            # 'Long: Energy Transfer LP' / 'Achtung: (...)' / 'ISIN: ...': skip up to two note lines
            j2 = j
            for _ in range(2):
                s_ = lines[j2].strip()
                if field_of(s_) or not re.match(r"^(achtung|hinweis|anmerkung|bitte|\()", s_, re.I) or len(s_) > 250:
                    break
                notes_in_block.append(s_)
                j2 = next_nonblank(j2 + 1)
            if notes_in_block and j2 < n and field_of(lines[j2].strip()):
                j = j2
            else:
                notes_in_block = []
        if not fld and j < n:
            nxt = field_of(lines[j].strip())
            if nxt and hdr and hdr[1]:
                starts_block = True
            elif (nxt and not hdr and (not is_intro(line) or is_name_line(line)) and len(line) <= 120
                  and nxt[0] in ID_FIELDS | {"exchange", "quote", "stop", "stop2", "limit"}):
                starts_block = True
        if hdr and (hdr[2] and section not in TRADE_SECTIONS):
            section, intro = "open", line
        if hdr and not hdr[1] and not starts_block:
            side = hdr[0]
            list_open = True
            gap = 0
            i += 1
            continue
        if hdr and hdr[1] and not starts_block:
            # 'Short: CarMax Inc. (ISIN: US1431301027): USD 71,20' - a list item behind its side.
            parsed = parse_line_item(hdr[1])
            if parsed:
                side = hdr[0]
                name, ident, rest = parsed
                item = Item("line", offsets[i], offsets[i] + len(lines[i]), name, side, section, intro, group)
                item.pid = ident
                item.extra = [rest] if rest else []
                if item_action(item):
                    items.append(item)
                list_open = True
                gap = 0
                i += 1
                continue
        if starts_block:
            gap = 0
            if hdr:
                side = hdr[0]
                name = hdr[1]
            else:
                name = line.rstrip(":").strip()
            item = Item("block", offsets[i], 0, name, side, section, intro, group)
            item.header = bool(hdr)
            item.extra.extend(notes_in_block)
            k = j if notes_in_block else i + 1
            last = i
            while k < n:
                s = lines[k].strip()
                if not s:
                    k += 1
                    continue
                f = field_of(s)
                if f:
                    canon, label, value = f
                    if canon in item.fields and canon in ID_FIELDS | {"limit", "exchange"}:
                        break  # the same field again: a new block without a name line
                    item.fields.setdefault(canon, value)
                    item.labels.setdefault(canon, label)
                    last = k
                    k += 1
                    continue
                if side_header(s) or is_intro(s):
                    break
                # A short free line inside the block, followed by more fields of this block.
                k2 = next_nonblank(k + 1)
                f2 = field_of(lines[k2].strip()) if k2 < n else None
                if f2 and f2[0] not in item.fields and f2[0] not in ID_FIELDS and len(s) <= 120:
                    item.extra.append(s)
                    last = k
                    k += 1
                    continue
                if BLOCK_FREE_LINE.match(s) and len(s) <= 160:
                    item.extra.append(s)
                    last = k
                    k += 1
                    continue
                break
            item.end = offsets[last] + len(lines[last])
            items.append(item)
            list_open = True
            i = last + 1
            continue

        if fld:  # a field line outside a block - ignore
            i += 1
            continue

        if is_intro(line):
            gap = 0
            kind = intro_kind(line)
            g = basket_label(line)
            if kind:
                section, intro = kind, line
                side = side_from_text(line)
                group = g
                list_open = True
            elif g:
                group = g  # a basket header keeps the section in force
                list_open = True
            else:
                section, intro, side, group = "", line, "", ""
                list_open = True
            i += 1
            continue

        g = basket_label(line) if len(line) <= 120 else ""
        if g and not parse_line_item(line):
            group = g
            i += 1
            continue

        # A line naming an instrument by its identifier, a few lines after the list, still belongs to it:
        # a note line ('Positionen in der Kategorie ... haben keinen Stoppkurs') or an item this reader
        # cannot read ('Silber (1 Feinunze) physisch ...') must not end the list.
        near = bool(section) and gap <= 4 and bool(HAS_ID.search(line))
        if list_open or near:
            parsed = parse_line_item(line)
            if parsed:
                name, ident, rest = parsed
                item = Item("line", offsets[i], offsets[i] + len(lines[i]), name, side, section, intro, group)
                item.pid = ident
                item.extra = [rest] if rest else []
                if item_action(item):
                    items.append(item)
                    list_open, gap = True, 0
                    i += 1
                    continue
            if list_open and section in ("close", "cancel", "reduce_or_close", "reduce") and is_bare_name(line):
                item = Item("line", offsets[i], offsets[i] + len(lines[i]), line.strip(" ."), side, section, intro, group)
                items.append(item)
                gap = 0
                i += 1
                continue
            if near:
                i += 1  # not read, but the list goes on; events_review.md lists the line
                continue
        if not (list_open or near) and HAS_ID.search(line):
            # 'China Evergrande Group (Kürzel: 3333): die Hälfte der Position wird glattgestellt' after a paragraph
            # of prose: a line that names its instrument and starts with what to do is an item on its own.
            parsed = parse_line_item(line)
            if parsed and STANDALONE_ACTION.match(parsed[2]):
                name, ident, rest = parsed
                item = Item("line", offsets[i], offsets[i] + len(lines[i]), name, side, "", intro, group)
                item.pid = ident
                item.extra = [rest]
                if item_action(item):
                    items.append(item)
                    i += 1
                    continue
        # Any other line is prose: one-line items stop until the next intro or side header.
        list_open = False
        i += 1
    return items


def is_bare_name(line: str) -> bool:
    """A short line that is just an instrument name (lists of closed or cancelled positions)."""
    if len(line) > 70 or len(line.split()) > 8 or NOT_INSTRUMENT.match(line):
        return False
    if re.search(r"[!?]|\b(wir|wird|werden|ist|sind|haben|unser|bei|mit|für|die|der|das|und)\b", line, re.I):
        return False
    if line.endswith(".") and not re.search(r"\b(Inc|Ltd|Corp|Co|plc|AG|SE|SA|S\.A|N\.V|Holdings?)\.$", line):
        return False
    return bool(re.match(r"^[A-ZÄÖÜ0-9]", line))


def basket_label(line: str) -> str:
    """Basket or pair label from a header-like line ('Automobilzuliefererbasket (zusammen eine Position)',
    'Folgende Positionen werden als Basket aufgenommen:'). Prose sentences give nothing."""
    low = line.lower()
    header_like = len(line) <= 90 and not line.endswith(".") and (line.endswith(":") or not NAME_STOPWORDS.search(line))
    if not header_like and not (is_intro(line) and len(line) <= 160):
        return ""
    if re.search(r"basket", low):
        m = re.search(r"([\wÄÖÜäöüß-]*basket[\wÄÖÜäöüß-]*)", line, re.I)
        return (m.group(1) if m else "basket").strip()
    if re.search(r"pair[ -]?trades?|pairtrades?|gegenübergestellt", low):
        return "pair"
    return ""


# ----------------------------------------------------------------------------------------------
# Items -> events
# ----------------------------------------------------------------------------------------------

def words(text: str, n: int) -> str:
    w = squash(text).split(" ")
    return " ".join(w[:n])


def make_evidence(intro: str, line: str) -> str:
    a = words(intro, 6) if intro else ""
    b = words(line, 8)
    return f"{a} … {b}" if a else b


def side_from_limit(label: str, action: str) -> str:
    low = label.lower()
    buy = low.startswith("kauf") or low.startswith("einstieg")
    sell = low.startswith("verkauf")
    if not (buy or sell):
        return ""
    if action in ("open", "add", "open_or_add"):
        return "long" if buy else "short"
    if action in ("reduce", "close", "reduce_or_close"):
        return "short" if buy else "long"
    return ""


def item_action(item: Item) -> str:
    """The action of one item: the section's, refined by the words on the item's own line."""
    rest = " ".join(item.extra).lower()
    section = item.section
    if item.kind == "line":
        if re.search(r"^(?:für\s+)?die\s+hälfte der position stopp", rest):
            return "stop_change"  # 'für die Hälfte der Position Stopp bei AUD 18,80': the first of two stops
        # 'die Hälfte der Position wird glattgestellt' halves; 'die restliche Hälfte ... wird geschlossen' closes
        half = (re.search(r"\bhälfte\b|halbiert|halbierung|hälftig", rest)
                and not re.search(r"(?:restliche|verbleibende|zweite)n?\s+hälfte", rest))
        if not half and re.search(r"kompletter verkauf|komplette position|komplett\w* eindeck|vollständige glattstellung|vollständig glatt|gesamten position|"
                                  r"position wird (?:geschlossen|aufgelöst|glattgestellt|komplett)|schließung|auflösung|100\s?%|"
                                  r"^(?:schließen|schliessen) der (?:long-|short-)?position", rest):
            return "close"
        if re.search(r"reduzierung|reduktion|reduziert|halbiert|halbierung|hälfte|hälftig|um \d+/\d+|abbau", rest) and section != "add":
            return "reduce"
        if re.search(r"verdoppelt|aufgestockt|aufstockung|ausgebaut|erhöht|weitere \d", rest):
            return "add"
        if not section:
            return ""
    else:
        weight = (item.fields.get("weight", "") + " " + rest).lower()
        if section in ("", "open", "open_or_add") and re.search(r"\bweitere\b", weight):
            return "add"
        if section not in ("", "open", "open_or_add", "add") and (
                "category" in item.fields or (item.header and "limit" in item.fields and "target" in item.fields)):
            return "open"  # a full new-position block (category, limit and target) right after another list
        if not section:
            f = item.fields
            if "limit" in f or "target" in f or "category" in f:
                return "open"
            if "stop" in f or "stop2" in f:
                return "stop_change"
            return "open"
    if section == "reduce_or_close":
        return "reduce" if re.search(r"reduz|halb|hälf|um \d", rest) else "close"
    if section == "stop":
        return "stop_change"
    if section == "target":
        return "target_change"
    if section == "limit":
        return "limit_change"
    if section in ("open", "add", "close", "reduce", "cancel", "open_or_add"):
        if item.kind == "block" and section == "close" and re.search(r"hälftig|50\s?%|halb", rest):
            return "reduce"
        return section
    return ""


def item_to_event(item: Item, lesson: Lesson) -> dict | None:
    action = item_action(item)
    if not action:
        return None
    ev = {c: "" for c in EVENT_COLUMNS}
    ev["action"] = action
    ev["name"] = squash(item.name)
    ev["source"] = "parsed"
    ev["rule"] = f"{item.kind}:{item.section or 'none'}"
    ev["_offset"] = item.start
    ev["_end"] = item.end
    ev["pair_or_basket"] = item.group
    notes = []

    if item.kind == "block":
        f = item.fields
        m = re.search(r"\((?:(ISIN|WKN|Kürzel|Ticker)\s*:?\s*([A-Z0-9:.]+)|([A-Z]{2}[A-Z0-9]{9}\d))\)", item.name)
        if m:
            canon = {"isin": "isin", "wkn": "wkn"}.get((m.group(1) or "isin").lower(), "ticker")
            f.setdefault(canon, m.group(2) or m.group(3))
            after = item.name[m.end():]  # 'Name (ISIN): Position wird verdoppelt': the words after the colon are no name
            item.name = (item.name[: m.start()] + ("" if after.lstrip().startswith(":") else after)).strip(" :")
        item.name = re.sub(r"\s*\((?:Anmerkung|Hinweis)[^)]*\)", "", item.name).strip()
        ev["name"] = squash(item.name)
        if "isin" in f:
            raw = re.sub(r"\s", "", f["isin"]).upper()
            raw = re.match(r"[A-Z0-9]*", raw).group(0)[:12]
            ev["isin_raw"] = raw
            if isin_ok(raw):
                ev["isin"], ev["isin_source"] = raw, "text"
        if "wkn" in f:
            ev["wkn"] = squash(f["wkn"]).split(" ")[0]
        if "ticker" in f:
            ev["ticker"] = squash(f["ticker"])
        if "exchange" in f:
            ev["exchange"] = squash(f["exchange"])
        cur = ""
        if "limit" in f:
            p, c, note = parse_price(f["limit"])
            ev["limit_price"], ev["limit_note"] = p, note
            cur = cur or c
        if "target" in f:
            p, c, note = parse_price(f["target"])
            ev["target_price"] = p
            cur = cur or c
        if "stop" in f:
            p, c, note = parse_price(f["stop"])
            ev["stop_price"] = p
            label = item.labels.get("stop", "")
            ev["stop_note"] = "; ".join(x for x in (label if re.search(r"\(|1|neu", label) else "", note) if x)
            cur = cur or c
        if "stop2" in f:
            p, c, note = parse_price(f["stop2"])
            ev["stop2_price"] = p
            ev["stop_note"] = "; ".join(x for x in (ev["stop_note"], item.labels.get("stop2", ""), note) if x)
            cur = cur or c
        if "quote" in f:
            p, c, note = parse_price(f["quote"])
            ev["quote_price"] = p
            cur = cur or c
        ev["currency"] = cur
        if "category" in f:
            ev["category"] = squash(f["category"])
        size = []
        if "weight" in f:
            size.append(f"{item.labels.get('weight', 'Gewichtung')}: {squash(f['weight'])}")
        for x in item.extra:
            if re.search(r"glattstell|position|reduzierung|halb|hälft|abbau|\d+\s?%", x, re.I) and not re.search(r"pair", x, re.I):
                size.append(squash(x))
        ev["size_note"] = "; ".join(size)
        pair = pair_partner(" ".join([f.get("category", ""), f.get("stop", ""), *item.extra]))
        if pair and norm_name(pair[len("pair with "):]) and norm_name(pair[len("pair with "):]) in norm_name(item.name):
            pair = "pair"
        if pair:
            ev["pair_or_basket"] = pair
        elif re.search(r"pair", f.get("category", ""), re.I) and not ev["pair_or_basket"]:
            ev["pair_or_basket"] = "pair"
        side = item.side_hint
        limit_side = side_from_limit(item.labels.get("limit", ""), action) if "limit" in f else ""
        if not side:
            side = limit_side
        elif limit_side and limit_side != side and action in ("open", "add", "open_or_add"):
            if side == "short" and limit_side == "long":
                side = "long"
                notes.append("listed under Short but bought (Kauflimit): a long position in a hedge instrument")
            else:
                notes.append(f"listed under {side.title()} but the limit is a {item.labels.get('limit')}")
        ev["side"] = side
        line_for_evidence = item.name if item.name else ""
        ev["evidence"] = make_evidence(item.intro, line_for_evidence or squash(f.get("isin", "")))
    else:
        kind, ident = item.pid
        if kind == "isin":
            ev["isin_raw"] = ident
            if isin_ok(ident):
                ev["isin"], ev["isin_source"] = ident, "text"
        elif kind == "wkn":
            ev["wkn"] = ident
        elif kind == "ticker":
            ev["ticker"] = ident
        rest = " ".join(item.extra)
        # limits named on the line ("Kauflimit EUR 1,90", "Verkaufslimit: bestens", "Limit: 3,60 USD")
        lim = re.search(r"((?:Kauf|Verkaufs)?-?[Ll]imit)\s*(?:von)?\s*:?\s*((?:[^;,]|,(?=\d))*?)\s*(?:;|,(?!\d)|\bund\b|$)", rest)
        side = item.side_hint
        if lim:
            p, c, note = parse_price(lim.group(2))
            ev["limit_price"], ev["limit_note"] = p, note
            ev["currency"] = c
            side = side or side_from_limit(lim.group(1), action)
        if action == "stop_change":
            head = rest.split("–")[0].split(" - ")[0]
            p, c, note = parse_price(head)
            ev["stop_price"] = p
            ev["currency"] = c or ev["currency"]
            if note and note not in ("neu",):
                notes.append(note)
            m = re.search(r"\((neu)\)", rest)
            if m:
                ev["stop_note"] = "neu"
            if not p and re.search(r"\bkein(?:en)?\s+stopp|\bohne\s+stopp|streichen\s+den\s+stopp|stopp\w*\s+entfällt", rest, re.I):
                ev["stop_note"] = "kein Stoppkurs"  # the stop is taken away: none in force from here on
            elif p and re.search(r"hälfte der position", rest, re.I):
                ev["stop_note"] = "für die Hälfte der Position"
            if re.search(r"vormals|zuvor|bisher", rest, re.I):
                notes.append(squash(rest)[:120])
        elif action == "target_change":
            p, c, note = parse_price(rest)
            ev["target_price"], ev["currency"] = p, c or ev["currency"]
        elif action == "limit_change" and not lim:
            p, c, note = parse_price(rest)
            ev["limit_price"], ev["currency"] = p, c or ev["currency"]
        size = re.search(r"((?:die )?Hälfte der Position|Position wird [^;,.]*|Reduzierung[^;,]*|kompletter Verkauf[^;,]*|vollständige Glattstellung[^;,]*|"
                         r"weitere [\d,]+\s?%|um [\d,/]+\s?%?|halbiert|verdoppelt)", rest, re.I)
        if size and action in ("add", "reduce", "close"):
            ev["size_note"] = squash(size.group(1))
        ev["side"] = side
        ev["evidence"] = make_evidence(item.intro, squash(text_line(lesson.text, item.start)))
    ev["note"] = "; ".join(notes)
    return ev


def pair_partner(text: str) -> str:
    m = re.search(r"pair(?:[ -]?trade)?\s+(?:mit|gegen|zu)\s+([A-Z][\w&.\- ]{1,40}?)(?:\s+bei\b|[.;,)]|$)", text, re.I)
    if m:
        return "pair with " + m.group(1).strip()
    return ""


def text_line(text: str, offset: int) -> str:
    end = text.find("\n", offset)
    return text[offset: end if end >= 0 else len(text)]


def parse_lesson(lesson: Lesson) -> list[dict]:
    events = []
    for item in scan_items(lesson.text):
        ev = item_to_event(item, lesson)
        if ev:
            events.append(ev)
    return events


# ----------------------------------------------------------------------------------------------
# Manual rows, aliases, instrument resolution
# ----------------------------------------------------------------------------------------------

# Closings the item scanner misses. Since 2025 the updates list them as
#   "Folgende Position wird geschlossen:" + one "Name (ISIN: CODE)" per line,
# and some only say it in prose: "... und schließen unsere Long-Position in Starbucks."
CLOSE_HEAD = re.compile(r"(?:Die |Bei )?[Ff]olgenden? (?:Position|Positionen) (?:wird|werden) (?:vollständig |komplett )?"
                        r"(geschlossen|glattgestellt|aufgelöst|verkauft|eingedeckt|reduziert|halbiert)\s*:?")
# One item per line: "[Long:|Short:] Name (ISIN: CODE)" or "(Kürzel: AG)", "(WKN: A1X3XX)", "(CUSIP: 912810TT5)";
# an explanation may follow after a colon ("...): vollständige Auflösung der Position").
LIST_ITEM = re.compile(r"^\s*(?:(Long|Short)\s*:?\s*)?([^\n():;]{2,90}?)\s*\(\s*([A-Za-zÄÖÜäöü]{2,8})?\s*:?\s*([A-Z0-9.]{1,12})\)"
                       r"\s*(?::.*)?[;.]?\s*$")
PROSE_CLOSE = re.compile(r"(?i:schließen|schliessen)\s+(?i:wir\s+)?(?i:unsere|die)\s+(Long|Short)-Position(?:en)?\s+(?:in|bei)\s+"
                         r"([A-Z][\w&\-]*(?:\s+[A-Z][\w&\-]*){0,2})")


def closing_lists(lesson: Lesson, existing: list[dict]) -> list[dict]:
    """Close/reduce events from closing lists and prose that parse_lesson did not produce."""
    have = {(e["isin"] or norm_name(e["name"])) for e in existing if e["action"] in ("close", "reduce")}
    out = []

    def add(action, side, name, code, offset, rule, line, ticker="", wkn=""):
        ev = {c: "" for c in EVENT_COLUMNS}
        ev.update(action=action, side=side, name=squash(name), source="parsed", rule=rule, _offset=offset,
                  _end=offset + len(line),
                  evidence=words(squash(line), 12), ticker=ticker, wkn=wkn)
        if code:
            ev["isin_raw"] = code
            if isin_ok(code):
                ev["isin"], ev["isin_source"] = code, "text"
            elif len(code) == 9:
                ev["note"] = f"CUSIP {code}"
        if "Hälfte" in line or "halbiert" in line:
            ev["action"], ev["size_note"] = "reduce", "die Hälfte"
        key = ev["isin"] or norm_name(ev["name"])
        if key not in have:
            have.add(key)
            out.append(ev)

    text = lesson.text
    for m in CLOSE_HEAD.finditer(text):
        action = "reduce" if m.group(1).lower() in ("reduziert", "halbiert") else "close"
        pos, found = m.end(), 0
        for line in text[pos:].split("\n")[:40]:
            if not line.strip():
                pos += len(line) + 1
                continue
            it = LIST_ITEM.match(line)
            if not it:
                # The list ends at the first line that is not an item (prose, the next heading, the signature),
                # and also before its first item at the intro of another list: on 07.02.2024 'VIX-Future mini'
                # (no identifier) was the only item and the stop list after it was read as closes.
                s_ = line.strip()
                if found or (is_intro(s_) and intro_kind(s_) not in ("", "close", "reduce", "reduce_or_close", "cancel")):
                    break
            else:
                found += 1
                side = (it.group(1) or "").lower()
                label, code = (it.group(3) or "").lower(), it.group(4).upper()
                if label in ("kürzel", "ticker") or (not isin_ok(code) and len(code) <= 6 and not label.startswith("wkn")):
                    add(action, side, it.group(2), "", pos, f"list:{action}", line, ticker=code)
                elif label.startswith("wkn"):
                    add(action, side, it.group(2), "", pos, f"list:{action}", line, wkn=code)
                else:
                    add(action, side, it.group(2), code, pos, f"list:{action}", line)
            pos += len(line) + 1
    for m in PROSE_CLOSE.finditer(text):
        add("close", m.group(1).lower(), m.group(2), "", m.start(), "prose:close", text_line(text, m.start()))
    return out


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [{k: (v or "").strip() for k, v in r.items() if k is not None} for r in rows if any((v or "").strip() for v in r.values())]


def find_evidence(text: str, evidence: str) -> int:
    """Offset of the evidence in the text (whitespace-insensitive), -1 if absent. ' … ' joins fragments."""
    flat, index = [], []
    for i, ch in enumerate(text):
        if ch.isspace():
            if flat and flat[-1] == " ":
                continue
            flat.append(" ")
        else:
            flat.append(ch)
        index.append(i)
    # index maps positions in the flattened string back to the text (approximately; fine for ordering)
    flat_s = "".join(flat)
    pos = 0
    first = -1
    for frag in [squash(x) for x in evidence.split("…")]:
        if not frag:
            continue
        k = flat_s.find(frag, pos)
        if k < 0:
            return -1
        if first < 0:
            first = k
        pos = k + len(frag)
    if first < 0:
        return -1
    return index[min(first, len(index) - 1)] if index else 0


LEGAL = re.compile(
    r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|ag|se|sa|s\.a|nv|n\.v|ab|asa|spa|s\.p\.a|"
    r"holdings?|group|groupe|gruppe|the|kgaa|co\. kg|& co|class [a-c]|cl [a-c]|adr|ord|reit|trust|international|intl)\b\.?",
    re.I,
)


COMPANY_WORDS = re.compile(r"\b(inc|incorporated|ltd|limited|plc|ag|se|nv|n\.v|spa|s\.p\.a|holdings?|group|kgaa)\b\.?", re.I)
FUND_WORDS = re.compile(r"\b(etf|etc|etn|ucits|fund|fonds|index|zertifikat|certificate|future|futures|mini)\b")


def norm_name(name: str) -> str:
    s = squash(name).lower()
    s = s.replace("&", " and ")
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[®™]", "", s)
    s = LEGAL.sub(" ", s)
    s = re.sub(r"[^a-z0-9äöüß ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


@dataclass
class Instruments:
    by_isin: dict = field(default_factory=dict)      # isin -> canonical name
    by_ticker: dict = field(default_factory=lambda: defaultdict(set))
    by_wkn: dict = field(default_factory=lambda: defaultdict(set))
    by_name: dict = field(default_factory=lambda: defaultdict(set))
    alias: dict = field(default_factory=dict)        # norm alias -> isin

    def learn(self, ev: dict) -> None:
        isin = ev.get("isin")
        if not isin:
            return
        self.by_isin.setdefault(isin, ev.get("name", ""))
        if ev.get("ticker"):
            self.by_ticker[ev["ticker"].upper()].add(isin)
        if ev.get("wkn"):
            self.by_wkn[ev["wkn"].upper()].add(isin)
        if ev.get("name"):
            self.by_name[norm_name(ev["name"])].add(isin)

    def resolve(self, ev: dict) -> tuple[str, str]:
        """(isin, how) for an event without a valid ISIN; ('', '') when nothing is certain."""
        nn = norm_name(ev.get("name", ""))
        if nn in self.alias:
            return self.alias[nn], "alias"
        for key, table, how in ((ev.get("wkn", ""), self.by_wkn, "wkn"), (ev.get("ticker", ""), self.by_ticker, "ticker")):
            hits = table.get(key.upper()) if key else None
            if hits and len(hits) == 1:
                return next(iter(hits)), how
        hits = self.by_name.get(nn)
        if hits and len(hits) == 1:
            return next(iter(hits)), "name"
        if nn and len(nn) >= 4:
            # A company ('HSBC Holding') is no prefix of a fund ('HSBC Hang Seng Tech UCITS ETF').
            company = bool(COMPANY_WORDS.search(ev.get("name", "")))
            cands = {i for k, v in self.by_name.items() for i in v
                     if k and not (company and FUND_WORDS.search(k))
                     and (k.startswith(nn + " ") or nn.startswith(k + " ") or k == nn)}
            if len(cands) == 1:
                return next(iter(cands)), "name prefix"
        return "", ""


def load_aliases() -> dict:
    out = {}
    for r in read_csv(ALIASES_CSV):
        if r.get("alias") and r.get("isin"):
            out[norm_name(r["alias"])] = r["isin"]
    return out


class InputError(Exception):
    pass


def merge_manual(lessons: list[Lesson], parsed: dict[str, list[dict]], manual_rows: list[dict]) -> list[str]:
    """Apply manual rows to the parsed events in place. Returns a list of problems (empty if clean)."""
    problems = []
    by_id = {l.lesson_id: l for l in lessons if l.lesson_id}
    by_title = {l.title: l for l in lessons}
    for n, r in enumerate(manual_rows, start=2):
        lesson = by_id.get(r.get("lesson_id", "")) if r.get("lesson_id") else None
        lesson = lesson or by_title.get(squash(r.get("update_title", "")))
        if lesson is None:
            problems.append(f"manual_events.csv line {n}: no lesson '{r.get('update_title')}' / id {r.get('lesson_id')}")
            continue
        if r.get("update_date") and lesson.date and r["update_date"] != lesson.date.isoformat():
            problems.append(f"manual_events.csv line {n}: date {r['update_date']} but lesson is {lesson.date}")
        action = r.get("action", "")
        if action not in ACTIONS:
            problems.append(f"manual_events.csv line {n}: unknown action '{action}'")
            continue
        evidence = r.get("evidence", "")
        offset = find_evidence(lesson.text, evidence) if evidence else -1
        if offset < 0:
            problems.append(f"manual_events.csv line {n}: evidence not found in '{lesson.title}': {evidence!r}")
            continue
        op = (r.get("op") or "add").lower()
        if op == "drop":
            target_isin = r.get("isin", "")
            target_name = norm_name(r.get("name", ""))
            hit = [e for e in parsed[lesson.key] if e["action"] in (action, e.get("_raw_action"))
                   and ((target_isin and target_isin in (e["isin"], e["isin_raw"])) or (target_name and norm_name(e["name"]) == target_name))]
            if not hit:
                problems.append(f"manual_events.csv line {n}: drop matches no parsed event in '{lesson.title}' ({action} {r.get('name')})")
            for e in hit:
                parsed[lesson.key].remove(e)
            continue
        if op != "add":
            problems.append(f"manual_events.csv line {n}: unknown op '{op}'")
            continue
        ev = {c: "" for c in EVENT_COLUMNS}
        for c in MANUAL_COLUMNS:
            if c in ev and r.get(c):
                ev[c] = r[c]
        if ev["isin"]:
            ev["isin_raw"] = ev["isin"]
            if isin_ok(ev["isin"]):
                ev["isin_source"] = "manual"
            else:
                problems.append(f"manual_events.csv line {n}: invalid ISIN {ev['isin']}")
                ev["isin"] = ""
        ev["source"] = "manual"
        ev["rule"] = "manual"
        ev["_offset"] = offset
        ev["_end"] = offset + len(text_line(lesson.text, offset))
        ev["_manual_line"] = n
        parsed[lesson.key].append(ev)
    return problems


# ----------------------------------------------------------------------------------------------
# Whole run
# ----------------------------------------------------------------------------------------------

@dataclass
class Result:
    lessons: list
    events: list
    problems: list
    unmatched: list
    open_state_notes: list
    unread: list = field(default_factory=list)


ID_LINE = re.compile(rf"\((?:{_LABELLED_ID})|^\s*(?:ISIN|WKN|CUSIP|Kürzel)\s*:", re.I)


def unread_lines(lesson: Lesson, events: list[dict]) -> list[str]:
    """Lines of a lesson that name an instrument by an identifier but lie outside every event's text: an item
    the reader missed, or a mention in prose. events_review.md lists them, so a missed trade gets seen."""
    spans = [(e["_offset"], e.get("_end") or e["_offset"]) for e in events if "_offset" in e]
    out, pos = [], 0
    for line in lesson.text.split("\n"):
        end = pos + len(line)
        if ID_LINE.search(line) and not any(a <= end and b >= pos for a, b in spans):
            out.append(squash(line)[:160])
        pos = end + 1
    return out


def default_inputs() -> list[Path]:
    paths = []
    for pattern in DEFAULT_INPUT_GLOBS:
        paths.extend(sorted(Path(p) for p in glob.glob(str(ROOT / pattern))))
    return paths


def run(paths: list[Path], manual_path: Path = MANUAL_CSV) -> Result:
    lessons = load_lessons(paths)
    parsed = {}
    for l in lessons:
        evs = parse_lesson(l)
        evs += closing_lists(l, evs)
        for e in evs:
            e["_raw_action"] = e["action"]
        parsed[l.key] = evs
    manual_rows = read_csv(manual_path)
    problems = merge_manual(lessons, parsed, manual_rows)

    # Order: date, lesson, position in the text. Then ids, ISIN resolution, open/add resolution.
    events = []
    for l in lessons:
        evs = sorted(parsed[l.key], key=lambda e: (e["_offset"], 0 if e["source"] == "parsed" else 1, e.get("_manual_line", 0)))
        for n, e in enumerate(evs, start=1):
            e["update_date"] = l.date.isoformat() if l.date else ""
            e["update_title"] = l.title
            e["lesson_id"] = l.lesson_id
            e["lesson_key"] = l.key
            e["event_id"] = f"{e['update_date'] or 'nodate'}-{l.key}-{n:02d}"
            e["_lesson"] = l
            events.append(e)

    inst = Instruments(alias=load_aliases())
    for e in events:
        inst.learn(e)
    for e in events:
        if not e["isin"]:
            isin, how = inst.resolve(e)
            if isin:
                e["isin"], e["isin_source"] = isin, how
    for e in events:  # learn again, so later events can use names first seen without ISIN
        inst.learn(e)
    unread = [(l, line) for l in lessons for line in unread_lines(l, parsed[l.key])]

    apply_holdings(events)
    state_notes: list[str] = []
    unmatched = find_unmatched(events)
    for e in events:
        if e["isin_raw"] and not isin_ok(e["isin_raw"]) and e["isin"] != e["isin_raw"]:
            e["note"] = "; ".join(x for x in (e["note"], f"ISIN in the text '{e['isin_raw']}' fails the check digit") if x)
    return Result(lessons, events, problems, unmatched, state_notes, unread)


def instrument_key(e: dict) -> str:
    return e["isin"] or ("name:" + norm_name(e["name"]))


def apply_holdings(events: list[dict]) -> None:
    """Walk the events in order, keeping which instruments are held and on which side.

    - Mixed sections ('neu aufgenommen bzw. aufgestockt') become add when the position is held, else open.
    - An event without a side takes the side of the held position (or of the last open of it).
    """
    held: dict[str, bool] = {}
    last_side: dict[str, str] = {}
    for e in events:
        k = instrument_key(e)
        if e["action"] == "open_or_add":
            e["action"] = "add" if held.get(k) else "open"
            e["note"] = join_notes(e["note"], "open or add decided by the holdings in the updates")
        if e["action"] == "reduce_or_close":
            e["action"] = "reduce"
        if not e["side"] and last_side.get(k):
            e["side"] = last_side[k]
            e["note"] = join_notes(e["note"], "side from the earlier open")
        if e["action"] in ("open", "add") and e["side"]:
            last_side[k] = e["side"]
        if e["action"] in ("open", "add", "reduce"):
            held[k] = True
        elif e["action"] == "close":
            held[k] = False


def join_notes(*parts: str) -> str:
    return "; ".join(p for p in parts if p)


def find_unmatched(events: list[dict]) -> list[dict]:
    """Closes and reductions without an earlier open (or add) of the same instrument."""
    seen_isin, seen_name = set(), set()
    out = []
    for e in events:
        if e["action"] in ("close", "reduce"):
            ok = (e["isin"] and e["isin"] in seen_isin) or (norm_name(e["name"]) in seen_name)
            if not ok:
                out.append(e)
        if e["action"] in ("open", "add"):
            if e["isin"]:
                seen_isin.add(e["isin"])
            seen_name.add(norm_name(e["name"]))
    return out


def write_events(events: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=EVENT_COLUMNS, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        for e in events:
            w.writerow({c: e.get(c, "") for c in EVENT_COLUMNS})


def write_review(res: Result, path: Path) -> None:
    """Counts per action and year, closes without an earlier open, and the problems, as markdown."""
    by_year = Counter((e["update_date"][:4], e["action"]) for e in res.events)
    years = sorted({y for y, _ in by_year})
    actions = sorted({a for _, a in by_year})
    lines = ["# Börsenbrief updates: parsed events", "",
             f"{len(res.lessons)} lessons, {len(res.events)} events.", "",
             "| action | " + " | ".join(years) + " |", "|---|" + "---|" * len(years)]
    for a in actions:
        lines.append(f"| {a} | " + " | ".join(str(by_year.get((y, a), 0)) for y in years) + " |")
    lines += ["", f"## Closes or reductions without an earlier open ({len(res.unmatched)})", "",
              "Most are positions opened before the updates begin (March 2020); the monthly issues go back to Nov 2017.", ""]
    for u in res.unmatched:
        lines.append(f"- {u.get('update_date', '')} {u.get('action', '')} {u.get('side', '')} {u.get('name', '')} {u.get('isin', '')}"
                     if isinstance(u, dict) else f"- {u}")
    lines += ["", f"## Lines that name an instrument but gave no event ({len(res.unread)})", "",
              "A mention in prose, or an item this reader cannot read. A trade among them goes into "
              "sources/homm/manual_events.csv.", ""]
    lines += [f"- {l.date.isoformat() if l.date else '?'} {l.title[:40]}: {line}" for l, line in res.unread]
    lines += ["", f"## Problems ({len(res.problems)})", ""] + [f"- {p}" for p in res.problems]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("inputs", nargs="*", help="lesson JSON files (default: the backup's BBU_lessons*.json + data/homm/new_updates/*.json)")
    ap.add_argument("--out", default=str(OUT_DIR), help="output folder (default data/homm/derived)")
    ap.add_argument("--manual", default=str(MANUAL_CSV), help="manual events CSV")
    args = ap.parse_args(argv)
    paths = [Path(p) for p in args.inputs] or default_inputs()
    if not paths:
        print("no input files", file=sys.stderr)
        return 2
    res = run(paths, Path(args.manual))
    out = Path(args.out)
    write_events(res.events, out / "events.csv")
    write_review(res, out / "events_review.md")
    counts = Counter(e["action"] for e in res.events)
    src = Counter(e["source"] for e in res.events)
    print(f"lessons {len(res.lessons)}; events {len(res.events)} ({dict(src)}); {dict(counts)}")
    print(f"unmatched closes/reductions: {len(res.unmatched)}; problems: {len(res.problems)}")
    for p in res.problems:
        print("  PROBLEM:", p)
    return 1 if res.problems else 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main())
