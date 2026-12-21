# Signal-Audit-And-Copy

Collects the trades a signal seller publishes and checks the reported track record against market prices.
Sending the trades to a broker follows later, as an example (dry-run first). See README.md for the pipeline.

## Facts

- **GitHub:** `StephanHQ/Signal-Audit-And-Copy`, branch `main`. Private until he makes it public: his decision of
  20 Dec 2026 is to publish it as it is, with the track record and the price cache. Commit and push only when he asks.
- **In git:** the code, the docs, the track record (`data/homm/derived/`) and the price cache (`data/prices/`).
  **Never in git:** the provider's own material (`data/homm/raw`: the issues and posts; "skip the newsletter for
  now", 18 Dec), `.env`, the browser profile and its cookies (`data/homm/browser/`), the course link
  (`data/homm/course_url.txt`), Yahoo's session cache (`data/prices/yfinance-cache/`), `.venv/`, `data/tmp/`.
  `.gitignore` lets in only `data/prices/` and `data/homm/derived/` from `data/`.
- **README track record:** `summarize.py` writes the section between the README's `track-record` markers on every
  run (the performance table, the checks, every open and closed trade); never edit that part by hand. Exit prices
  there are on the basis of his entry price (a later split or spin-off marked ¹); `trades.csv` keeps the market's
  price on today's basis.
- **Homm source:** `data/homm/raw` is a symlink to the backup in
  `/Volumes/ATM_project/AI_Stock_Analyst/repo/freehomes/boersenbrief/` (that repo uses it as answer-key material).
- **Updating:** `scripts/update_homm.sh` captures new lessons (`sources/homm/auto_capture.py` runs `capture.js` in
  its own Chrome profile, `data/homm/browser/`, without a window), then parses, refreshes prices, rebuilds the trades
  and the summary. Exit code 2 = logged out. Only the user logs in: he runs `auto_capture.py --login`, which fills
  e-mail and password from `.env` or the Keychain, and he clicks "Anmelden". Claude never runs `--login`, never
  reads `.env` values and never types the password. `scripts/move_downloads.sh` is only for a capture by hand.
- **The Mac's own disk is nearly full:** every run keeps its temporary files, downloads and caches in `data/tmp`,
  `data/prices` and `.venv` on the SSD. Keep it that way.
- **Listings:** `build_trades.py` picks, per instrument and the currency its table names, the market listing whose
  prices match his printed ones (`data/homm/derived/listings.csv` says which and why); no match, no market prices.
- **Another machine:** clone, then `python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt`. The SSD
  (same path) brings `data/homm/raw`; log in again with `--login`. Without the SSD, `build_trades.py --offline` and
  `summarize.py` still run from what git holds.
- **Python 3.14 and yfinance 1.6.0**, in `.venv`. With Python 3.15 or yfinance 1.8.0 the price requests failed here.
  curl_cffi's own name lookup fails now and then on this Mac, so `signal_audit_and_copy/prices.py` hands it the
  addresses from the system resolver. Run scripts with `.venv/bin/python -I`.
- **The tables before 2020-07** list tickers or WKNs with share counts and are not read yet. The track record starts
  in July 2020. Returns in the 2020-21 tables were printed in euros for foreign positions; from 2022 in the
  instrument's own currency.
- **His overall performance** is printed as text until October 2019 (40% after costs since launch) and once more in
  January 2021 (more than 15% a year over 38 months). Later issues show it only as a chart, a picture that no text
  search finds: 2022-07 p. 13, then after the portfolio tables in at least 33 issues since 2023-02 (2024-06 p. 72,
  2025-02 p. 63...). `reported_curve.csv` holds the quarters read off two of them: up to 2023 from 2024-02 p. 53,
  later ones from 2026-10 p. 67. The two charts agree within half a point where no other line covers his.
- **README opening:** "Why I built this, and how it went" is written by hand, from the user's own notes (19 Dec 2026).
  Its numbers come from `reported_curve.csv`, `portfolio.py` and the index prices; update them together.

## State (21 Dec 2026)

- 490 trades from the tables of July 2020 to October 2026 (442 closed, 48 open); 97% of the printed prices match the
  market within 3%. Since 18 Dec a trade in the latest table is also checked for a closing update or a crossed stop
  after that table (the stop in force each day): 15 of the October table's 63 ended so, 2 by his update of 14 Oct and
  13 at stops (not confirmed until his updates after 30 Oct are read). Of the 48 still open, most have no known stop.
- Fixed 21 Dec (the user asked whether the trades at -40% and worse are real; they are, ADMA -47% is disputable: his
  stop of 13.00 was crossed on 24 Mar 2026, a week before his closing update, -23.6% at the stop). Then the whole
  pipeline was checked. Closed trades: mean +0.4% -> +1.3%, median -2.9% -> -2.8%; the account estimate from
  2020-07: +33.4% -> +46.2%. The fixes:
  - `build_trades.py`: a closed trade used the last stop of its window from the first day on, before he had set it
    (61 trades); now the stop in force each day, as for open trades. Stops he took away ("kein Stoppkurs", "ohne",
    "Stopp entfällt", a table's "ohne Stopp" from 2024-04) no longer count; "Stoppkurs 1: Einstiegskurs" is the entry.
    A close he reports afterwards uses his date and price (AMC: -36.9% -> +32.6%, stopped at 2.32 on 12 Jan 2021).
    A steady price gap over a trade's own tables (over 10% with two, 3% from three) puts his entry and stops on the
    market's basis: Continental, Yahoo adjusted for the Sep 2025 spin-off (+10.3% -> -11.9%). Ticker-only rows take
    the ISIN the e-mails give for that ticker (Catabasia, a typo, joined Catabasis).
  - `parse_updates.py`: 1,466 -> 1,587 events. Lists after a bare "Long" or a "Short-Positionen:" heading, items with
    ';' or an ID without a closing bracket, lines that name their own action after prose; a closing list ran into the
    stop list after it (07.02.2024: AbbVie, GSK, Pershing Square, Kraft Heinz were closed, only their stops moved);
    "die Hälfte der Position wird glattgestellt" is a halving; a company name ("HSBC Holding") is no prefix of a fund.
    events_review.md lists every line that names an instrument and gave no event (10 left, all prose or before the
    tables). `manual_events.csv` (new): 8 events said only in prose, each with its evidence.
  - `parse_issues.py`: 2020-10/11 read the weight as the return, and in 2020 price pairs were guessed (Sarepta,
    Booking, E.ON entry and current swapped or taken from the stop); the 2020 layout is now read in its fixed order.
    'CUSIP:' takes the code beside it, '-' is no identifier (bonds and platinum were split into two trades).
  - `summarize.py`: the winners/losers table shows the exit on his entry's basis (Santhera's exit read 13.52 against
    an entry of 8.35, after its 1:10 reverse split).
  Known gaps left: the two-stop rule (2022-24) and partial sales (next points), e-mail-only trades, the tables'
  stop column (only its "ohne Stopp" is used), PAIR legs get no events, updates after 30 Oct 2026, and whether an
  exit should be at a crossed stop when his closing update comes later (ADMA). Figures in the 18-19 Dec points below
  are from before these fixes unless they are updated.
- Fixed 18 Dec: `parse_issues.py` skipped a table page without its own "Long-/Short-Positionen" heading (34 pages,
  388 rows, 2023-02 to 2024-02 and 2025-01 to 2026-06: Samsung, gold, silver, Disney...). And a fixed ratio to a
  listing now needs printed prices that moved more than 6% (a T-Bill under a bond fund's ISIN, his slip, matched by
  chance). Neither changes the picture much.
- `sources/homm/portfolio.py` (18 Dec, not in the pipeline yet; the README's opening quotes it): an account with the
  same amount in every open position, rebalanced daily, from 2020-07-07 to 2026-12-17: +46.2% (+6.1% a year, worst
  drop -11.7%; 21 Dec, after the fixes);
  his longs alone +82.5% (+9.8%), his shorts -15.6%; S&P 500 with dividends +151.1% (+15.4%), DAX +99.5% (+11.3%).
  His own +40% after costs (Nov 2017 to Oct 2019) compares with S&P 500 +18.4% and DAX -10.2% in that time.
  Prices go through the same currency and unit conversion as `build_trades.py` (raw prices gave absurd results).
- "Are we missing something?" (18 Dec, a check in the scratchpad, not in the repo yet): 32 trades were opened by
  e-mail and ended before any table (25% won, mean -7.2%; his X-File from 2024-04 gives his own entry and exit);
  with them, dividends and T-bill interest on idle cash the account ends at +39.4% (+5.3% a year), best case
  (interest on short proceeds too) +48.1%. Weekly/monthly beta to the S&P 500 is about 0.0-0.1 (long book 0.5-0.6,
  his shorts are the more volatile stocks), so 10% S&P 500 + 90% T-bills (+31.5%) is the fair comparison, before
  his costs, borrow fees and subscription. Not in the trade list yet: e-mail-only trades, stops printed in the
  tables' "Stopps" column (only stops from e-mails are used).
- His own performance statements (18 Dec, read in every issue; scripts in `data/tmp/analysis-20261218/`): a total
  every month until 2020; 2021-01 says the TRP's performance was calculated per end 2020 for the last time (about
  15% a year over 38 months); later only 2022-03 (crash list), 2022-07 (a chart since launch, +80.7% by May 2022,
  Sharpe 2.5, correlation 0.28) and 2023-02 (2022: +5%); the charts after that were found on 19 Dec (next point).
  Position weights are printed only in the tables of 2020-07 to 2020-11; from 2020-12 only category weights, as
  pie charts (2021-06 p. 43, 2025-02 p. 62, 2026-10 p. 66). Against our rebuild: 2022 (+5%) and 6 of the
  chart's 8 quarters from mid-2020 agree within about 2 points; Q4 2020 (+11.4%) and Q1 2021 (+10.5%) do not
  (longs + shorts -1.7% and 0.0%; with his own weights Oct 7-Dec 8 2020 -1.8%); those two quarters match his longs
  alone (+7.0%, +9.7%) while his shorts lost 15.8% and 21.8%. 2022-03 says "over +50% in the Covid crash"; his own
  chart shows +5.5% for Q1 2020.
- His chart up to Q3 2026 (19 Dec): +142% since Q3 2017. It fits the July 2022 chart, which starts one quarter later
  (that first quarter was about +6%), except for Q2 and Q3 2020. His S&P 500 line is the price index (+203.7%, the
  same as Yahoo's); with dividends it is +251%. From the end of 2019: he +72%, S&P 500 +137% (+162% with dividends).
  Against `portfolio.py` (21 Dec): +36% and +46% from Q1 2021 to Q3 2026, but single years differ (2024: +10% and
  +18%, 2025: +12% and +20%); Q4 2020 and Q1 2021 show +8.0% and +9.5% where our rebuild has -0.7% and +2.5%.
- His Sharpe ratios (19 Dec, `his_sharpe.py`): 2.21 (2019-03, 12 months; his monthly points give about 2.0), 1.3
  (2019-11, "DZM Berechnungen"; his S&P 500 -0.4 and DAX -0.64 come from taking the yearly 2.33% off each monthly
  return, done right the S&P was +0.43; his own 1.3 cannot come from that formula), 2.5 (2022-07; a data table
  hidden under the chart reproduces his four benchmark values exactly, and that formula gives 1.86 on his own
  yearly figures). Our rebuild: 0.28 (Jul 2020-May 2022), 0.30 overall; volatility about half the S&P's, not a
  quarter; correlation 0.15-0.17, so his low-correlation claim holds.
- What the trade list leaves out (19 Dec, `partials.py`, `two_stops.py`): his partial sales (73 e-mails, 38 priced
  trades: +101 points, +61 of them First Majestic sold on the 1 Feb 2021 silver spike) and the two-stop rule of
  2022-2024 (half at stop 1, rest at stop 2; 37 trades: -74 points, we sell all at stop 1). Net +0.06 points a trade.
- A fund's view (19 Dec, `fund_view.py`, monthly, against the S&P 500 and T-bills): whole account alpha +1.6% a year
  (t 0.5), beta 0.08; long book alpha 0.0% (beta 0.60), short book +2.2% (t 0.35). By period: 2020-07 to 2023-12
  Sharpe -0.03; 2024-2025 Sharpe 2.63, alpha +11.3% (t 3.1), not gold (without metals Sharpe 1.94, alpha +10.2%,
  t 2.0); 2026 Sharpe -1.22. Turnover 2.3 a year (85 trades a year, 37 positions); after costs and a 1.5% + 15% fee
  about +2.2% a year against T-bills +3.1%.
- What changed in 2024 (19 Dec, `what_changed.py`): no announced new strategy. Shorts held fell from 12-13 (2020-22)
  to 6 (2023-24), then 16 (2025) and 21 (2026); median first-stop distance at opening 23-32% (2020-22), 13% (2023),
  12% (2024), 18% (2025), 23% (2026); two stops ("Stoppkurs 1/2") Aug 2022 to Nov 2024; average loss -7.6% in 2024
  (profit factor 2.9). 2023 had the same settings and lost. 2024-25 gain: 42% from positions held since before 2024;
  gold/silver, China/Korea, tobacco and US AI tech about two thirds. 2024-04 p19: "bewusst defensiv", tight stops.
- Open: November and December 2026 (waits for the user's login); 314 table rows without market prices, 103 exits
  without a closing update, 88 trades without an entry date; a portfolio result (equity curve, drawdown, benchmark)
  with an assumed position size, since he publishes none; a demo provider so a clone can run; the broker step.
- Parked at the user's word (18 Dec 2026): the monthly issues of November 2017 to June 2020 (older table layout; the
  period of his only overall figures). The issues from July 2020 on stay the base of the trade list.
- Name and description chosen by the user (18 Dec 2026): Signal-Audit-And-Copy (until then Signal-Copier, package
  `signalcopier`); "Collects the trades a signal seller publishes and checks the reported track record against
  market prices. Sending the trades to a broker follows later, as an example." The same sentence is the GitHub
  description.
- He named Homm himself (18 Dec 2026): the README links Homm's English Wikipedia page and shows the track record
  with every trade. What may be shown to others is his decision, if the repo is ever shared.
