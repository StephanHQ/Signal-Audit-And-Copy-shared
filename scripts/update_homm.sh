#!/bin/bash
# Bring the Homm track record up to date: new lessons from the member site, then every step after it.
#   scripts/update_homm.sh            capture (browser without a window), parse, prices, trades, summary
#   scripts/update_homm.sh --no-capture   the same without visiting the site (after a capture by hand)
# Logged out (exit 2): run  .venv/bin/python -I sources/homm/auto_capture.py --login  and log in yourself.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
# Temporary files on the SSD, not on the Mac's own (nearly full) disk.
export TMPDIR="$PWD/data/tmp" && mkdir -p "$TMPDIR"
if [ "${1:-}" != "--no-capture" ]; then
  set +e; $PY -I sources/homm/auto_capture.py; rc=$?; set -e
  if [ $rc -eq 2 ]; then
    # Logged out: a note on the Mac's screen, so an unattended run does not fail unseen.
    osascript -e 'display notification "Log in once: .venv/bin/python -I sources/homm/auto_capture.py --login" with title "Börsenbrief: logged out"' 2>/dev/null || true
    exit 2
  fi
  if [ $rc -ne 0 ]; then echo "capture reported problems (see above); going on with what was saved"; fi
fi
$PY sources/homm/parse_updates.py
$PY sources/homm/parse_issues.py
$PY -I scripts/fetch_prices.py 2>&1 | grep -v -i -E "warning|inplace|whatsnew|sort_index|set_index|df\.|quotes\.|dividends\.|splits\.|columns=|^\s*$" || true
$PY -I sources/homm/build_trades.py 2>&1 | grep -v -i -E "warning|inplace|whatsnew|sort_index|set_index|df\.|quotes\.|dividends\.|splits\.|columns=|delisted|^\s*$" || true
$PY -I sources/homm/summarize.py
echo "done: data/homm/derived/trades.csv and track_record.md"
