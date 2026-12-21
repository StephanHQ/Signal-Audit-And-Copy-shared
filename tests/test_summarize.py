import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sources/homm"))
import summarize as s  # noqa: E402


def test_readme_part_between_markers_is_replaced(tmp_path):
    r = tmp_path / "README.md"
    r.write_text("intro\n<!-- track-record:start: note -->\nold\n<!-- track-record:end -->\nrest\n")
    assert s.put_in_readme("new table", r)
    assert r.read_text() == "intro\n<!-- track-record:start: note -->\nnew table\n<!-- track-record:end -->\nrest\n"


def test_readme_without_markers_stays_as_it_is(tmp_path):
    r = tmp_path / "README.md"
    r.write_text("no markers\n")
    assert not s.put_in_readme("new table", r)
    assert r.read_text() == "no markers\n"


def test_exit_on_entry_basis_undoes_a_later_split():
    # Santhera: long at 8.35, then a 10:1 consolidation; Tesla: short at 699.73, then a 3:1 split.
    g = pd.DataFrame({"side": ["long", "short"], "entry_avg_reported": [8.35, 699.73], "return_pct": [-83.81, -12.16]})
    assert s.exit_on_entry_basis(g).round(2).tolist() == [1.35, 784.82]


def test_prices_and_returns_are_written_plainly():
    assert [s.price(v) for v in (3985.0, 13.52, 124.2661, 0.0123, float("nan"))] == ["3,985.00", "13.52", "124.27", "0.0123", "–"]
    assert [s.signed(v) for v in (12.345, -4.0, float("nan"))] == ["+12.3%", "-4.0%", "–"]
