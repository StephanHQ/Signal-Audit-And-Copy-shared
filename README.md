# Signal-Audit-And-Copy

Collects the trades a signal seller publishes and checks the reported track record against market prices.
Sending the trades to a broker follows later, as an example.

The first source is the Börsenbrief of [Florian Homm](https://en.wikipedia.org/wiki/Florian_Homm), a German stock
newsletter with a long/short model portfolio (`sources/homm/`). The steps are the same for any provider that
publishes trade signals: a new source is a new folder under `sources/`.

## Why I built this, and how it went

The letter is said to have beaten the S&P 500 since 2020. I bought it in December 2025 to copy its trades, in two
steps: first collect them in a clean format, then send them to my broker automatically. Only the first step is built.
I placed the trades by hand, and only the ones that made sense to me.

In the first quarter of 2026 his trades came out close to zero by my estimate (his own chart shows +2.8%), and mine a little below them, mostly because I often read his signals late. I think there were two reasons: he mostly stayed away from AI and tech stocks, and Trump's policies made
the market hard to predict. I stopped following the letter in the second quarter. For the letter as a whole that wasn't
a mistake: by his own chart it lost about 1% in the second quarter and stayed flat in the third. I still have to check
it for the trades I copied.

**How did he do against the S&P 500?** He was strongest in a weak market: in 2022 he stayed slightly positive while the S&P 500 lost 19%. Over the whole period the index was ahead: from the end of 2019 to September 2026 his portfolio gained about 72% by his own chart, and the S&P 500 137% (162% with dividends).

**Do his trades confirm the chart?** From April 2021 to September 2026, yes: his chart shows +36%, and my estimate
from the single trades ([portfolio.py](sources/homm/portfolio.py)) comes to +46%, although single years differ. Two
strong quarters before that (the end of 2020 and the start of 2021) don't show up in the trades.

**What the checks don't cover:**

- **They start in July 2020.** I have every issue from November 2017 to October 2026, but the older tables have a
  different layout that the program can't read yet.
- **He doesn't say how big each position is.** Until November 2020 he printed the sizes. Since then he only weights
  whole categories, such as dividend stocks or precious metals, and says that a core position should be at least 5% of
  the portfolio. So my estimate puts the same amount into every position. That's the simplest choice, but he probably
  didn't do that.

<!-- track-record:start: written by sources/homm/summarize.py on every update; change that script, not this part -->
## Track record: Florian Homm's Börsenbrief

His monthly tables from 2020-07 to 2026-10, checked against market prices up to 2026-12-17: 490 trades (250 long, 240 short), 442 closed and 48 still open. Returns are per trade, from his own entry price (averaged when he added to a position) to the exit, in the currency of his table, before costs, dividends, fees and position sizes: they are not a portfolio return. The whole report is in [track_record.md](data/homm/derived/track_record.md), every trade with all its columns in [trades.csv](data/homm/derived/trades.csv).

| group | trades | with a return | won | mean | median | best | worst |
|---|---|---|---|---|---|---|---|
| all closed | 442 | 385 | 45% | 1.3% | -2.8% | 157.1% | -83.8% |
| long | 219 | 180 | 48% | 4.3% | -0.0% | 157.1% | -83.8% |
| short | 223 | 205 | 42% | -1.3% | -5.6% | 77.8% | -47.2% |
| closed in 2020 | 73 | 52 | 42% | -3.2% | -4.2% | 70.7% | -47.2% |
| closed in 2021 | 41 | 31 | 48% | 6.5% | -1.9% | 157.1% | -50.4% |
| closed in 2022 | 78 | 66 | 50% | 3.7% | -0.1% | 111.2% | -83.8% |
| closed in 2023 | 48 | 42 | 36% | 0.4% | -6.4% | 51.9% | -58.3% |
| closed in 2024 | 67 | 61 | 56% | 6.1% | 1.1% | 81.4% | -29.2% |
| closed in 2025 | 63 | 63 | 48% | 5.3% | -2.2% | 104.7% | -26.6% |
| closed in 2026 | 72 | 70 | 36% | -7.0% | -9.9% | 36.7% | -51.2% |
| exit known (update or stop) | 339 | 319 | 43% | 0.2% | -4.7% | 157.1% | -83.8% |
| still open (latest price) | 48 | 47 | 83% | 21.7% | 16.8% | 110.3% | -70.6% |

- **His own figures:** the last overall result he printed for the newsletter is +142% (chart, from Q3 2017 to Q3 2026, issue 2026-10). It starts before the tables checked here (2020-07), so it is not the result of these trades alone.
- **His printed prices:** 96.9% of 2,890 are within 3% of the market close on the table's date (85.8% within 1%).
- **His entry prices:** 351 lie inside the market's range on the day he announced them, 29 outside; 110 could not be checked (no date, no market data, or averaged).
- **How trades ended:** 257 at a stop the market crossed, 67 with a closing update, 66 left the table without either (priced on the next table's date), 37 left without market data, and 15 after his last table (next point).
- **Since his last table (2026-10):** 15 of its positions have ended, 2 with his closing update and 13 at a stop he had set, crossed by the market. His updates after 2026-10-30 are not read yet, so those stops are not confirmed by him. 48 positions are still open.

In the lists below, an opening date like "2026-07 (table)" means no opening update was found: it is the month of the first table that lists the trade. Newest first.

<details>
<summary>Open trades (48)</summary>

| Opened | Side | Instrument | Currency | Entry | Latest price | Return |
|---|---|---|---|---|---|---|
| 2026-09-11 | long | Waste Management Inc | USD | 214.30 | 234.51 | +9.4% |
| 2026-08-20 | short | Ford Motor Co | USD | 14.29 | 11.62 | +18.7% |
| 2026-08-20 | long | Ferrari NV | EUR | 364.80 | 363.34 | -0.4% |
| 2026-08-20 | short | DoorDash Inc | USD | 219.01 | 169.58 | +22.6% |
| 2026-07-28 | short | State Street SPDR Russell 2000 US Small Cap UCITS ETF | EUR | 75.79 | 72.81 | +3.9% |
| 2026-07-28 | long | Evolution AB | SEK | 734.80 | 896.38 | +22.0% |
| 2026-07-01 | long | Tarsus Pharmaceuticals Inc | USD | 63.91 | 79.81 | +24.9% |
| 2026-07-01 | long | Beam Therapeutics Inc | USD | 34.64 | 28.61 | -17.4% |
| 2026-07-01 | long | Kura Oncology Inc | USD | 10.98 | 7.09 | -35.5% |
| 2026-07-01 | long | Travere Therapeutics Inc | USD | 57.35 | 60.19 | +5.0% |
| 2026-07-01 | short | The Chemours Co | USD | 20.07 | 10.89 | +45.7% |
| 2026-07-01 | long | UroGen Pharma Ltd | USD | 37.11 | 31.30 | -15.7% |
| 2026-06-17 | short | K+S AG | EUR | 13.69 | 12.34 | +9.9% |
| 2026-06-17 | long | CF Industries Holdings Inc | USD | 105.45 | 106.97 | +1.4% |
| 2026-05-27 | short | Stellantis NV | EUR | 7.05 | 2.63 | +62.7% |
| 2026-05-27 | long | Deckers Outdoor Corp | USD | 112.65 | 74.03 | -34.3% |
| 2026-05-27 | short | Puma SE | EUR | 29.45 | 18.57 | +37.0% |
| 2026-04-02 | long | Linde PLC | USD | 500.00 | 490.30 | -1.9% |
| 2026-02-19 | short | Cullen/Frost Bankers Inc | USD | 143.42 | 129.71 | +9.6% |
| 2026-02-19 | short | Continental AG | EUR | 73.00 | 74.92 | -2.6% |
| 2026-02-19 | short | Renault SA | EUR | 31.27 | 26.68 | +14.7% |
| 2026-02-19 | short | Volkswagen AG | EUR | 101.80 | 63.90 | +37.2% |
| 2026-02-19 | short | Valley National Bancorp | USD | 13.14 | 12.22 | +7.0% |
| 2026-02-19 | short | Bank OZK | USD | 49.18 | 43.06 | +12.4% |
| 2025-10-23 | short | Hennes & Mauritz AB | SEK | 180.00 | 168.80 | +6.2% |
| 2025-08-27 | long | Rio Tinto PLC | GBp | 4,585.50 | 5,940.06 | +29.5% |
| 2025-08-27 | long | Arcutis Biotherapeutics Inc | USD | 15.79 | 33.21 | +110.3% |
| 2025-08-27 | long | Axsome Therapeutics Inc | USD | 121.17 | 141.53 | +16.8% |
| 2025-08-01 | long | Nestle SA | CHF | 70.42 | 84.50 | +20.0% |
| 2025-04-29 | long | Johnson & Johnson | USD | 150.82 | 251.64 | +66.8% |
| 2025-04-29 | long | Merck & Co Inc | USD | 79.29 | 137.32 | +73.2% |
| 2025-04-17 | long | CD Projekt SA | PLN | 221.40 | 295.50 | +33.5% |
| 2025-04-17 | short | RTL Group SA | EUR | 34.65 | 29.20 | +15.7% |
| 2025-04-08 | long | Novartis AG | CHF | 89.72 | 129.32 | +44.1% |
| 2025-03-21 | long | Omega Healthcare Investors | USD | 37.51 | 48.01 | +28.0% |
| 2025-03-21 | short | Douglas Emmett | USD | 16.09 | 9.77 | +39.3% |
| 2025-02-26 | short | iShares USD High Yield Corp Bond UCITS ETF | EUR | 86.46 | 83.75 | +3.1% |
| 2024-10-03 | long | Biomarin Pharmaceutical Inc | USD | 62.72 | 65.29 | +4.1% |
| 2024-04-02 | long | Enbridge Inc. | CAD | 48.68 | 66.54 | +36.7% |
| 2023-12-13 | long | British American Tobacco p.l.c. | GBp | 2,515.01 | 4,442.01 | +76.6% |
| 2022-11-15 | long | iShares Core € Corp Bond UCITS ETF | EUR | 115.30 | 117.53 | +1.9% |
| 2022-08-15 | long | Nuveen Preferred and Income Term Fund | USD | 8.44 | – | – |
| 2020-07 (table) | long | Clinuvel Pharmaceuticals Ltd | AUD | 18.35 | 5.39 | -70.6% |
| 2020-06-03 | long | Imperial Brands plc | GBp | 2,030.13 | 3,619.92 | +78.3% |
| 2020-05-24 | long | WisdomTree Physical Silver ETC | USD | 23.34 | 39.08 | +67.4% |
| 2020-05-24 | long | WisdomTree Physical Swiss Gold ETC | USD | 260.65 | 351.04 | +34.7% |
| 2020-03-24 | long | Altria Group Inc | USD | 48.81 | 75.35 | +54.4% |
| 2020-03-02 | long | Philip Morris CR | EUR | 577.73 | 657.51 | +13.8% |

</details>

<details>
<summary>Closed trades (442)</summary>

| Opened | Closed | Side | Instrument | Currency | Entry | Exit | Return | How it ended |
|---|---|---|---|---|---|---|---|---|
| 2026-08-31 | 2026-11-20 | long | Joint Stock Company Kaspi.kz | USD | 105.59 | 85.00 | -19.5% | stop hit (after the last table) |
| 2026-05-12 | 2026-11-19 | long | Marex Group PLC | USD | 55.55 | 61.00 | +9.8% | stop hit (after the last table) |
| 2025-03-07 | 2026-11-12 | short | iShares Core DAX® UCITS ETF (DE) | EUR | 191.66 | 221.90 | -15.8% | stop hit (after the last table) |
| 2026-07-28 | 2026-11-05 | short | Lanxess AG | EUR | 15.35 | 13.90 | +9.4% | stop hit (after the last table) |
| 2026-09-23 | 2026-11-04 | short | Charter Communications Inc | USD | 116.75 | 123.00 | -5.3% | stop hit (after the last table) |
| 2026-08-20 | 2026-11-02 | short | CarMax Inc | USD | 58.50 | 58.50 | +0.0% | stop hit (after the last table) |
| 2026-07-28 | 2026-11-02 | short | Ares Management Corp | USD | 127.78 | 133.01 | -4.1% | stop hit (after the last table) |
| 2026-08-20 | 2026-10-30 | short | International Paper Co | USD | 40.39 | 36.50 | +9.6% | stop hit (after the last table) |
| 2026-07-01 | 2026-10-30 | short | Capri Holdings Ltd | USD | 18.49 | 17.75 | +4.0% | stop hit (after the last table) |
| 2026-09-23 | 2026-10-29 | short | Builders FirstSource Inc | USD | 59.90 | 59.50 | +0.7% | stop hit (after the last table) |
| 2026-08-20 | 2026-10-28 | short | Etsy Inc | USD | 81.69 | 93.10 | -14.0% | stop hit (after the last table) |
| 2026-07-28 | 2026-10-26 | long | Gaztransport & Technigaz SA | EUR | 190.10 | 183.01 | -3.7% | stop hit (after the last table) |
| 2026-06-22 | 2026-10-14 | long | Federal Home Loan Mortgage Corporation | USD | 5.99 | 2.92 | -51.2% | closed by update (after the last table) |
| 2026-06-22 | 2026-10-14 | long | Federal National Mortgage Association | USD | 6.36 | 3.15 | -50.5% | closed by update (after the last table) |
| 2025-04-17 | 2026-10-06 | long | The Walt Disney Co | USD | 83.37 | 103.42 | +24.1% | stop hit (after the last table) |
| 2026-04-17 | 2026-09-28 | long | Sprouts Farmers Market Inc | USD | 72.78 | 62.20 | -14.5% | stop hit |
| 2026-04-28 | 2026-09-16 | long | Nike Inc | USD | 45.38 | 36.00 | -20.7% | stop hit |
| 2026-04-28 | 2026-08-08 | long | Ryanair Holdings PLC | EUR | 22.16 | 24.98 | +12.7% | left the table, no reason given |
| 2026-01-28 | 2026-08-08 | short | Wynn Resorts Ltd | USD | 113.87 | 102.54 | +9.9% | left the table, no reason given |
| 2026-07-01 | 2026-07-20 | short | Bunge Global SA | USD | 106.38 | 120.00 | -12.8% | stop hit |
| 2026-04-28 | 2026-07-15 | short | Southwest Airlines Co | USD | 37.96 | 49.25 | -29.7% | closed by update |
| 2025-02-24 | 2026-07-15 | long | Starbucks Corp | USD | 112.93 | 105.12 | -6.9% | closed by update |
| 2025-01-02 | 2026-07-14 | short | Dropbox Inc | USD | 30.33 | 30.00 | +1.1% | stop hit |
| 2026-04-17 | 2026-07-08 | short | Dutch Bros Inc | USD | 52.01 | 64.93 | -24.8% | left the table, no reason given |
| 2026-04-17 | 2026-07-08 | short | e.l.f. Beauty Inc | USD | 66.15 | 74.15 | -12.1% | left the table, no reason given |
| 2026-04-17 | 2026-07-08 | long | McDonald's Corp | USD | 307.31 | 278.24 | -9.5% | left the table, no reason given |
| 2026-04-17 | 2026-07-08 | long | Ulta Beauty Inc | USD | 531.00 | 455.12 | -14.3% | left the table, no reason given |
| 2025-08-27 | 2026-06-25 | short | Aflac Inc | USD | 101.79 | 120.00 | -17.9% | stop hit |
| 2026-01-15 | 2026-06-24 | short | Avolta AG | CHF | 46.86 | 53.00 | -13.1% | stop hit |
| 2026-01-28 | 2026-06-15 | long | Booking Holdings Inc | USD | 206.46 | 174.64 | -15.4% | closed by update |
| 2026-01-28 | 2026-06-15 | short | International Flavors & Fragrances Inc | USD | 73.56 | 78.36 | -6.5% | closed by update |
| 2026-01-28 | 2026-06-15 | short | MGM Resorts International | USD | 33.59 | 48.62 | -44.8% | closed by update |
| 2026-01-28 | 2026-06-15 | long | Procter & Gamble Co | USD | 148.00 | 150.46 | +1.7% | closed by update |
| 2025-09-18 | 2026-06-05 | short | Simon Property Group | USD | 182.00 | 209.99 | -15.4% | stop hit |
| 2025-11-28 | 2026-06-03 | long | Mastercard Inc | USD | 548.13 | 470.02 | -14.2% | stop hit |
| 2026-04-28 | 2026-05-08 | short | Moderna Inc | USD | 48.54 | 56.50 | -16.4% | stop hit |
| 2026-03-31 | 2026-04-17 | short | Hyatt Hotels Corp | USD | 142.26 | 167.99 | -18.1% | stop hit |
| 2026-03-31 | 2026-04-17 | short | Wayfair Inc | USD | 72.88 | 82.50 | -13.2% | stop hit |
| 2026-01-15 | 2026-04-17 | short | BXP Inc | USD | 66.47 | 57.30 | +13.8% | stop hit |
| 2025-07-23 | 2026-04-17 | short | Tesla Inc | USD | 441.52 | 404.79 | +8.3% | stop hit |
| 2026-01-15 | 2026-04-16 | short | Kilroy Realty Corp | USD | 38.48 | 31.00 | +19.4% | stop hit |
| 2026-01-15 | 2026-04-14 | short | Vornado Realty Trust | USD | 33.57 | 28.00 | +16.6% | stop hit |
| 2026-01-15 | 2026-04-09 | short | Hilton Grand Vacations Inc | USD | 46.53 | 44.30 | +4.8% | stop hit |
| 2026-03-04 | 2026-04-08 | short | Microchip Technology Inc | USD | 72.52 | 72.02 | +0.7% | stop hit |
| 2026-01-15 | 2026-04-01 | short | Goodyear Tire & Rubber Co | USD | 9.01 | 6.80 | +24.5% | stop hit |
| 2025-07-23 | 2026-04-01 | short | Cellnex Telecom SA | EUR | 30.39 | 28.30 | +6.9% | stop hit |
| 2025-08-27 | 2026-03-31 | long | ADMA Biologics Inc | USD | 17.02 | 9.01 | -47.1% | closed by update |
| 2025-01-02 | 2026-03-23 | long | Microsoft Corp. | USD | 425.53 | 383.02 | -10.0% | closed by update |
| 2025-10-23 | 2026-03-20 | long | Tomra Systems ASA | NOK | 128.80 | 110.00 | -14.6% | stop hit |
| 2025-04-29 | 2026-03-20 | long | Roche Holding AG | CHF | 263.10 | 305.01 | +15.9% | stop hit |
| 2025-12-19 | 2026-03-09 | long | Rational AG | EUR | 662.00 | 662.99 | +0.1% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Siemens Healthineers AG | EUR | 44.53 | 40.00 | -10.2% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Interpump Group SpA | EUR | 46.70 | 34.92 | -25.2% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Komatsu Ltd | JPY | 5,031.00 | 6,640.92 | +32.0% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Nintendo Co Ltd | JPY | 10,650.00 | 8,606.27 | -19.2% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Subaru Corp | JPY | 3,507.00 | 2,674.44 | -23.7% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Bridgestone Corp | JPY | 3,629.00 | 3,381.14 | -6.8% | left the table, no reason given |
| 2025-12-19 | 2026-03-09 | long | Billerud AB | SEK | 92.35 | 75.60 | -18.1% | left the table, no reason given |
| 2025-04-29 | 2026-03-09 | long | Thermo Fisher Scientific Inc | USD | 421.82 | 496.23 | +17.6% | stop hit |
| 2026-01-15 | 2026-02-18 | short | Caesars Entertainment Inc | USD | 24.34 | 20.12 | +17.3% | stop hit |
| 2025-11-28 | 2026-02-18 | short | Klarna Group PLC | USD | 31.42 | 19.90 | +36.7% | stop hit |
| 2025-06-13 | 2026-02-05 | long | Tencent Holdings Ltd | HKD | 530.00 | 549.98 | +3.8% | stop hit |
| 2025-09-18 | 2026-02-04 | short | Macerich Co | USD | 17.73 | 19.40 | -9.4% | stop hit |
| 2025-09-30 | 2026-01-29 | short | Deere & Co | USD | 463.00 | 535.00 | -15.6% | stop hit |
| 2025-09-30 | 2026-01-22 | short | Fifth Third Bancorp | USD | 44.93 | 53.10 | -18.2% | stop hit |
| 2025-09-30 | 2026-01-21 | short | Citizens Financial Group Inc | USD | 53.76 | 62.25 | -15.8% | stop hit |
| 2024-12-19 | 2026-01-13 | long | Adobe Inc. | USD | 444.95 | 310.00 | -30.3% | stop hit |
| 2025-11-19 | 2026-01-09 | short | SPDR Russell 2000 US Small Cap UCITS ETF | EUR | 59.16 | 65.00 | -9.9% | stop hit |
| 2025-06-18 | 2026-01-07 | short | Unibail-Rodamco-Westfield SE | EUR | 82.16 | 95.00 | -15.6% | stop hit |
| 2025-03 (table) | 2026-01-07 | long | 52-Week US T-Bill | USD | 96.49 | – | – | left the table, no market data |
| 2024-06 (table) | 2026-01-07 | long | 30 Year US-T Govt. Note | USD | 85.81 | – | – | left the table, no market data |
| 2025-06-18 | 2026-01-06 | short | Nissan Motor Co., Ltd | JPY | 361.60 | 415.01 | -14.8% | stop hit |
| 2023-08-02 | 2025-12-14 | long | iShares $ Treasury Bond 20+yr UCITS ETF | EUR | 3.25 | 2.74 | -15.5% | closed by update |
| 2025-11 (table) | 2025-12-08 | long | Nuveen Preferred and Income Term Fund | USD | 8.44 | 8.20 | -2.8% | left the table, no reason given |
| 2025-08-27 | 2025-12-08 | short | Prudential PLC | GBp | 965.60 | 1,120.00 | -16.0% | stop hit |
| 2025-10-23 | 2025-12-05 | short | Zions Bancorp NA | USD | 52.13 | 56.00 | -7.4% | stop hit |
| 2025-04-29 | 2025-11-21 | short | Caesars Entertainment Inc | USD | 29.23 | 21.00 | +28.2% | stop hit |
| 2025-05-26 | 2025-11-14 | long | Samsung Electronics Co | KRW | 54,000.00 | 97,502.40 | +80.6% | stop hit |
| 2025-06-13 | 2025-11-08 | long | Alibaba Group Holding Ltd. | HKD | 111.10 | 160.10 | +44.1% | left the table, no reason given |
| 2025-06-18 | 2025-10-27 | short | Barratt Redrow PLC | GBp | 462.10 | 410.02 | +11.3% | stop hit |
| 2025-09-30 | 2025-10-15 | long | MercadoLibre Inc | USD | 2,475.00 | 2,079.99 | -16.0% | stop hit |
| 2025-08-27 | 2025-10-14 | long | BioCryst Pharmaceuticals Inc | USD | 8.55 | 6.62 | -22.6% | stop hit |
| 2025-06-18 | 2025-10-07 | short | Bellway PLC | GBp | 2,850.00 | 2,519.97 | +11.6% | stop hit |
| 2025-06-13 | 2025-09-23 | long | Baidu Inc. | HKD | 85.25 | 125.00 | +46.6% | stop hit |
| 2025-07-08 | 2025-09-08 | short | Charter Communications Inc | USD | 415.97 | 263.89 | +36.6% | left the table, no reason given |
| 2025-04-08 | 2025-09-08 | long | Broadcom Inc | USD | 168.90 | 345.65 | +104.7% | left the table, no reason given |
| 2025-02-26 | 2025-09-08 | short | United Bankshares Inc | USD | 35.30 | 38.21 | -8.2% | left the table, no reason given |
| 2025-04-29 | 2025-09-04 | short | Six Flags Entertainment Corp | USD | 36.01 | 25.00 | +30.6% | stop hit |
| 2025-02-24 | 2025-09-04 | short | Clorox Co | USD | 156.25 | 124.00 | +20.6% | stop hit |
| 2025-08-01 | 2025-08-28 | short | Royal Caribbean Group | USD | 309.46 | 365.01 | -17.9% | stop hit |
| 2025-07-08 | 2025-08-26 | short | Jefferies Financial Group Inc | USD | 55.85 | 63.30 | -13.3% | stop hit |
| 2025-01-29 | 2025-08-22 | short | Russell 2000 US Small Cap UCITS ETF | EUR | 64.00 | 58.50 | +8.6% | stop hit |
| 2025-04-08 | 2025-08-19 | long | Oracle Corp | USD | 132.29 | 241.01 | +82.2% | stop hit |
| 2025-07-08 | 2025-08-13 | short | Builders FirstSource Inc | USD | 127.40 | 141.50 | -11.1% | stop hit |
| 2025-06-18 | 2025-08-11 | long | BYD Co Ltd. | HKD | 126.50 | 110.00 | -13.0% | stop hit |
| 2025-06-13 | 2025-08-01 | long | Xiaomi Corporation | HKD | 54.00 | 52.80 | -2.2% | stop hit |
| 2025-06-18 | 2025-07-23 | short | Toyota Motor Corp | JPY | 2,556.00 | 2,800.10 | -9.6% | stop hit |
| 2025-04-08 | 2025-07-22 | long | NVIDIA Corp | USD | 104.00 | 165.00 | +58.6% | stop hit |
| 2025-07-08 | 2025-07-10 | short | Moelis & Co | USD | 64.10 | 71.00 | -10.8% | stop hit |
| 2024-08-14 | 2025-07-09 | short | iShares STOXX Europe 600 Banks | EUR | 25.44 | 28.54 | -12.2% | stop hit |
| 2025-04-29 | 2025-07-08 | short | Las Vegas Sands Corp | USD | 39.03 | 49.40 | -26.6% | stop hit |
| 2025-04-29 | 2025-07-03 | short | Bank OZK | USD | 43.07 | 51.50 | -19.6% | stop hit |
| 2025-04-29 | 2025-07-03 | short | PENN Entertainment Inc | USD | 16.00 | 18.75 | -17.2% | stop hit |
| 2025-02-26 | 2025-06-30 | short | Citizen Financial Group | USD | 39.50 | 44.80 | -13.4% | stop hit |
| 2024-11-28 | 2025-06-11 | short | Pfizer Inc | USD | 25.83 | 24.50 | +5.2% | stop hit |
| 2024-12-19 | 2025-05-30 | short | Etsy Inc | USD | 56.76 | 55.00 | +3.1% | stop hit |
| 2025-04-29 | 2025-05-12 | short | United Parks & Resorts Inc | USD | 43.51 | 52.00 | -19.5% | stop hit |
| 2025-02-24 | 2025-05-12 | short | Dutch Bros Inc. | USD | 57.40 | 69.00 | -20.2% | stop hit |
| 2024-12-19 | 2025-05-08 | short | Bank of America | USD | 43.96 | 42.00 | +4.5% | stop hit |
| 2025-03-28 | 2025-05-05 | short | iShares MDAX UCITS ETF (DE) | EUR | 231.90 | 242.01 | -4.4% | stop hit |
| 2025-04-08 | 2025-04-30 | long | Infineon Technologies AG | EUR | 25.86 | 29.00 | +12.1% | stop hit |
| 2025-03-10 | 2025-04-28 | short | iShares STOXX Europe 600 Technology UCITS ETF | EUR | 78.26 | 74.00 | +5.4% | stop hit |
| 2024-12-19 | 2025-04-24 | short | DocuSign Inc | USD | 93.33 | 81.00 | +13.2% | stop hit |
| 2024-10-03 | 2025-04-23 | short | Visteon Corp | USD | 90.83 | 76.00 | +16.3% | stop hit |
| 2025-04-03 | 2025-04-09 | short | Cullen/Frost Bankers | USD | 118.04 | 112.50 | +4.7% | stop hit |
| 2025-01-22 | 2025-04-09 | short | GlobalFoundries Inc. | USD | 42.83 | 36.00 | +15.9% | stop hit |
| 2025-02-18 | 2025-04-07 | long | China Waters Affairs Group | HKD | 5.10 | 6.00 | +17.6% | stop hit |
| 2025-02-24 | 2025-04-03 | long | The Estee Lauder Companies | USD | 73.85 | 58.50 | -20.8% | stop hit |
| 2024-12-19 | 2025-03-24 | short | JetBlue Airways Corp | USD | 7.07 | 5.60 | +20.8% | stop hit |
| 2025-01-29 | 2025-03-13 | long | Baidu Inc. | HKD | 87.40 | 89.50 | +2.4% | stop hit |
| 2025-01-29 | 2025-03-13 | long | Tencent Holdings Ltd | HKD | 503.50 | 499.98 | -0.7% | stop hit |
| 2025-02-26 | 2025-03-12 | long | JD.com Inc | HKD | 166.70 | 155.00 | -7.0% | stop hit |
| 2023-08-03 | 2025-03-12 | long | iShares S&P 500 Consumer Staples Sector UCITS ETF | EUR | 8.07 | 8.40 | +4.1% | stop hit |
| 2024-11-06 | 2025-03-10 | long | Edwards Lifesciences Corp | USD | 68.27 | 68.70 | +0.6% | stop hit |
| 2024-09-06 | 2025-03-07 | short | Krispy Kreme Inc | USD | 11.57 | 6.22 | +46.2% | left the table, no reason given |
| 2024-08-14 | 2025-03-07 | long | VanEck Junior Gold Miners UCITS | EUR | 35.94 | 42.98 | +19.6% | left the table, no reason given |
| 2025-01-22 | 2025-03-05 | short | Heidelberg Materials AG | EUR | 133.60 | 155.26 | -16.2% | stop hit |
| 2025-01-22 | 2025-02-27 | long | Applied Materials Inc | USD | 198.21 | 160.00 | -19.3% | stop hit |
| 2020-07 (table) | 2025-02-24 | long | GoldMoney Inc | CAD | 9.75 | 8.25 | -15.4% | closed by update |
| 2025-01-22 | 2025-02-12 | short | TX Group AG | CHF | 178.20 | 210.01 | -17.9% | stop hit |
| 2024-11-19 | 2025-02-06 | short | ArcelorMittal SA | EUR | 24.90 | 26.50 | -6.4% | stop hit |
| 2024-11-28 | 2025-02-04 | long | Merck & Co Inc | USD | 102.88 | 89.00 | -13.5% | stop hit |
| 2024-10-20 | 2025-01-27 | short | Universal Music Group NV | EUR | 23.01 | 26.00 | -13.0% | stop hit |
| 2024-11-06 | 2025-01-08 | long | CD Projekt SA | PLN | 161.00 | 184.51 | +14.6% | left the table, no reason given |
| 2024-11-06 | 2025-01-06 | long | Coca-Cola Co | USD | 64.42 | 61.00 | -5.3% | stop hit |
| 2024-10-20 | 2024-12-11 | long | The Geo Group Inc | USD | 15.24 | 27.65 | +81.4% | stop hit |
| 2023-08-03 | 2024-12-10 | long | iShares S&P 500 Utilities Sector UCITS ETF | EUR | 6.85 | 8.80 | +28.5% | stop hit |
| 2024-11-28 | 2024-12-09 | short | Moderna Inc | USD | 43.25 | 46.00 | -6.4% | stop hit |
| 2024-02-05 | 2024-12-03 | short | RTL Group SA | EUR | 35.44 | 25.00 | +29.5% | stop hit |
| 2024-11-06 | 2024-12-02 | short | iShares Core DAX UCITS ETF (DE) | EUR | 161.76 | 165.50 | -2.3% | stop hit |
| 2024-10-03 | 2024-11-18 | short | Continental AG ¹ | EUR | 55.40 | 62.00 | -11.9% | stop hit |
| 2023-11-26 | 2024-11-15 | long | The Kraft Heinz Company | USD | 35.49 | 31.50 | -11.2% | stop hit |
| 2024-11-06 | 2024-11-14 | long | Medtronic plc | USD | 91.00 | 86.00 | -5.5% | stop hit |
| 2024-06 (table) | 2024-11-08 | long | 26 Weeks US-T Bill | USD | 97.55 | – | – | left the table, no market data |
| 2024-02-05 | 2024-11-08 | long | Alibaba Group Holding Ltd. | USD | 72.17 | 94.19 | +30.5% | left the table, no reason given |
| 2024-08-14 | 2024-11-07 | short | SPDR Russell 2000 US Small Cap UCITS ETF | EUR | 54.94 | 64.16 | -16.8% | stop hit |
| 2024-06-27 | 2024-11-06 | long | Brookfield Renewable Corp | USD | 29.11 | 29.11 | +0.0% | stop hit |
| 2024-03 (table) | 2024-10-31 | long | 100-jährige Österreich Anleihe | EUR | 67.50 | – | – | closed by update |
| 2024-10-03 | 2024-10-18 | short | Adient PLC | USD | 21.67 | 23.00 | -6.1% | stop hit |
| 2024-09 (table) | 2024-10-09 | long | Bitcoin | USD | 56,828.30 | – | – | left the table, no market data |
| 2024-08 (table) | 2024-10-09 | short | Charter Communications Inc. | USD | 367.80 | 334.04 | +9.2% | left the table, no reason given |
| 2024-06-27 | 2024-10-09 | long | Johnson & Johnson | USD | 146.80 | 160.64 | +9.4% | left the table, no reason given |
| 2024-02-27 | 2024-10-09 | long | Visa Inc. | USD | 281.90 | 276.94 | -1.8% | left the table, no reason given |
| 2022-10-31 | 2024-10-08 | long | Novartis AG | CHF | 84.59 | 97.70 | +15.5% | stop hit |
| 2023-10-04 | 2024-09-12 | long | Roche Holding AG | CHF | 244.80 | 259.00 | +5.8% | stop hit |
| 2024-08-05 | 2024-09-10 | long | Nike Inc. | USD | 72.00 | 79.00 | +9.7% | stop hit |
| 2024-08-14 | 2024-09-06 | long | Swiss Re AG | CHF | 119.00 | 116.50 | -2.1% | stop hit |
| 2024-08-14 | 2024-09-06 | long | Alkermes PLC | USD | 26.40 | 26.87 | +1.8% | stop hit |
| 2024-06-05 | 2024-09-06 | long | CD Projekt SA | PLN | 132.80 | 170.00 | +28.0% | stop hit |
| 2023-12-29 | 2024-09-05 | long | Coca-Cola Co. | USD | 58.71 | 71.00 | +20.9% | stop hit |
| 2023-10-04 | 2024-09-04 | long | Takeda Pharmaceutical Company Limited | JPY | 4,324.00 | 4,324.00 | +0.0% | stop hit |
| 2024-02-27 | 2024-08-19 | short | Clorox Co. | USD | 151.40 | 146.99 | +2.9% | stop hit |
| 2024-08-05 | 2024-08-15 | short | CarMax Inc. | USD | 75.66 | 80.00 | -5.7% | stop hit |
| 2023-10 (table) | 2024-08-08 | long | Sandoz AG | CHF | 24.00 | 34.00 | +41.7% | stop hit |
| 2024-05-29 | 2024-08-05 | long | Gerdau SA | USD | 3.47 | 2.93 | -15.6% | stop hit |
| 2024-02-27 | 2024-08-05 | long | RWE AG | EUR | 30.90 | 30.84 | -0.2% | stop hit |
| 2023-03-03 | 2024-08-05 | long | iShares MSCI EM Asia UCITS ETF | EUR | 147.30 | 150.19 | +2.0% | stop hit |
| 2024-02-05 | 2024-08-02 | long | The Goldman Sachs Group Inc. | USD | 384.85 | 478.98 | +24.5% | stop hit |
| 2024-02-05 | 2024-08-02 | long | JPMorgan Chase & Co. | USD | 173.68 | 203.88 | +17.4% | stop hit |
| 2024-06-27 | 2024-07-30 | short | Hasbro Inc. | USD | 57.80 | 65.50 | -13.3% | stop hit |
| 2024-02-05 | 2024-07-25 | long | Bank of America Corp. | USD | 33.14 | 41.90 | +26.4% | stop hit |
| 2023-06-06 | 2024-07-24 | long | Pershing Square Holdings Ltd. | USD | 34.10 | 52.00 | +52.5% | stop hit |
| 2024-06-27 | 2024-07-22 | short | Vestas Wind Systems A/S | EUR | 23.37 | 21.67 | +7.3% | stop hit |
| 2024-05-29 | 2024-07-19 | long | Intel Corporation | USD | 30.51 | 33.00 | +8.2% | stop hit |
| 2024-06-27 | 2024-07-16 | short | Rocket Companies Inc | USD | 13.88 | 15.10 | -8.8% | stop hit |
| 2024-05-03 | 2024-07-15 | short | Citizen Financial Group | USD | 35.54 | 38.80 | -9.2% | stop hit |
| 2024-05-03 | 2024-07-12 | short | Cullen/Frost Bankers Inc | USD | 107.89 | 103.01 | +4.5% | stop hit |
| 2024-03-28 | 2024-07-12 | short | Cellnex Telecom SA | EUR | 32.80 | 33.90 | -3.4% | stop hit |
| 2024-05-03 | 2024-07-11 | short | United Bankshares Inc | USD | 34.27 | 33.34 | +2.7% | stop hit |
| 2024-05-03 | 2024-07-01 | short | Zions Bancorp NA | USD | 43.56 | 43.56 | +0.0% | stop hit |
| 2024-05-03 | 2024-06-28 | short | Bank OZK | USD | 47.20 | 40.50 | +14.2% | stop hit |
| 2024-02-27 | 2024-06-27 | long | PDD Holdings Inc. | USD | 129.60 | 134.01 | +3.4% | stop hit |
| 2023-10-04 | 2024-06-27 | long | GSK plc | GBp | 1,490.20 | 1,503.46 | +0.9% | stop hit |
| 2024-02-08 | 2024-06-26 | long | China Water Affairs Group Ltd | HKD | 4.18 | 5.80 | +38.8% | stop hit |
| 2024-02-05 | 2024-06-20 | long | Nintendo Co. | JPY | 8,389.00 | 8,399.91 | +0.1% | stop hit |
| 2024-02-05 | 2024-06-20 | long | Baidu Inc. | USD | 102.73 | 90.00 | -12.4% | stop hit |
| 2024-04-16 | 2024-05-28 | short | Ocado Group PLC | GBp | 358.20 | 403.01 | -12.5% | stop hit |
| 2024-04-16 | 2024-05-08 | short | Macerich Co | USD | 15.78 | 15.70 | +0.5% | stop hit |
| 2024-02-05 | 2024-05-07 | long | The Walt Disney Co. | USD | 96.70 | 107.25 | +10.9% | stop hit |
| 2024-02-27 | 2024-05-06 | short | Roblox Corp. | USD | 40.46 | 40.00 | +1.1% | stop hit |
| 2023-12-29 | 2024-04-23 | short | Charter Communications Inc. | USD | 388.43 | 270.00 | +30.5% | stop hit |
| 2023-11-26 | 2024-04-23 | long | VanEck Gold Miners ETF | EUR | 29.45 | 33.50 | +13.8% | stop hit |
| 2023-11-26 | 2024-04-12 | long | AbbVie Inc. | USD | 138.70 | 163.00 | +17.5% | stop hit |
| 2023-05 (table) | 2024-04-08 | short | iShares EURO STOXX Banks 30-15 UCITS ETF | EUR | 10.67 | 13.79 | -29.2% | left the table, no reason given |
| 2023-03-13 | 2024-03-22 | short | SPDR Russell 2000 US Small Cap UCITS ETF | EUR | 49.13 | 55.39 | -12.7% | stop hit |
| 2023-08-03 | 2024-03-21 | short | Royal Caribbean Cruises Ltd. | USD | 129.90 | 137.01 | -5.5% | stop hit |
| 2022-11-17 | 2024-03-21 | short | iShares Core DAX® UCITS ETF | EUR | 141.55 | 152.00 | -7.4% | stop hit |
| 2024-02-27 | 2024-03-14 | short | PayPal Holdings Inc | USD | 58.61 | 64.00 | -9.2% | stop hit |
| 2023-11 (table) | 2024-03-07 | long | 30 Year US-T Govt. Note | USD | 85.81 | – | – | left the table, no market data |
| 2023-08-03 | 2024-03-06 | short | Lyxor FTSE MIB (DR) UCITS ETF | EUR | 28.83 | 32.70 | -13.4% | stop hit |
| 2024-01 (table) | 2024-02-07 | short | VIX Future mini (long, 14. Feb) | USD | 14.80 | – | – | left the table, no market data |
| 2023-08-03 | 2024-01-08 | short | TopBuild Corp. | USD | 288.42 | – | – | left the table, no market data |
| 2023-09-05 | 2023-12-13 | short | CarMax Inc. | USD | 82.97 | 71.20 | +14.2% | stop hit |
| 2023-10-30 | 2023-12-08 | short | Prudential Financial Inc. | USD | 90.69 | 99.80 | -10.1% | stop hit |
| 2023-08-03 | 2023-12-06 | short | Toll Brothers, Inc. | USD | 80.06 | 89.60 | -11.9% | stop hit |
| 2023-10-30 | 2023-12-01 | short | The Home Depot Inc. | USD | 281.10 | 319.75 | -13.8% | stop hit |
| 2023-10-30 | 2023-11-24 | short | Ross Stores Inc. | USD | 114.69 | 131.50 | -14.7% | stop hit |
| 2023-09 (table) | 2023-11-08 | long | Anleihen 7 Year US-T Govt. Note | USD | 98.53 | – | – | left the table, no market data |
| 2023-05-04 | 2023-11-03 | short | Volkswagen AG | EUR | 151.30 | 115.96 | +23.4% | stop hit |
| 2023-06-26 | 2023-10-26 | long | Xtrackers FTSE Vietnam Swap UCITS ETF 1C: | EUR | 26.35 | 23.87 | -9.4% | stop hit |
| 2023-06-06 | 2023-10-13 | long | Optionalitäten Aixtron SE | EUR | 30.02 | 30.00 | -0.1% | stop hit |
| 2023-05-05 | 2023-10-09 | long | Average Grower Bristol-Myers Squibb Co. | USD | 60.45 | 56.10 | -7.2% | stop hit |
| 2023-08-03 | 2023-10-04 | short | Hexagon AB (publ) | SEK | 102.50 | 93.20 | +9.1% | closed by update |
| 2023-02-09 | 2023-10-04 | long | Omega Healthcare Investors Inc | USD | 27.71 | 32.84 | +18.5% | closed by update |
| 2023-08-03 | 2023-09-11 | long | China Water Affairs Group Limited | HKD | 6.58 | 5.54 | -15.8% | stop hit |
| 2023-08 (table) | 2023-09-07 | long | Anleihen 7 Year US-T Govt. Note | USD | 98.53 | – | – | left the table, no market data |
| 2023-03 (table) | 2023-09-07 | short | iShares NASDAQ 100 ETF USD ACC | EUR | 650.80 | 809.60 | -24.4% | left the table, no reason given |
| 2023-07-05 | 2023-09-06 | long | Euronav NV | EUR | 13.80 | 14.79 | +7.2% | stop hit |
| 2023-02-09 | 2023-09-06 | long | Physicians Realty Trust | USD | 15.41 | 13.89 | -9.9% | stop hit |
| 2023-08-02 | 2023-09-05 | short | Consumer Portfolio Services, Inc. | USD | 12.30 | 8.46 | +31.2% | closed by update |
| 2023-06-06 | 2023-09-05 | long | NanoXplore Inc. | CAD | 3.19 | 3.00 | -6.0% | closed by update |
| 2023-02-03 | 2023-08-09 | long | Microsoft Corp. | USD | 262.97 | 322.01 | +22.4% | stop hit |
| 2023-06-26 | 2023-08-08 | short | Ceridian HCM Holding Inc. | USD | 64.54 | – | – | left the table, no market data |
| 2023-04 (table) | 2023-08-08 | long | 52-Week US T-Bill Feb 24 | USD | 95.99 | – | – | left the table, no market data |
| 2023-02 (table) | 2023-08-08 | long | Alibaba Group Holding Ltd. | EUR | 84.65 | 84.65 | +0.0% | stop hit |
| 2023-02-03 | 2023-08-04 | long | Apple Inc. | USD | 156.68 | 184.00 | +17.4% | stop hit |
| 2023-04-04 | 2023-08-03 | long | Verizon Communications Inc. | USD | 39.29 | 33.00 | -16.0% | stop hit |
| 2023-02-03 | 2023-07-21 | long | Meta Platforms Inc. | USD | 194.23 | 295.00 | +51.9% | stop hit |
| 2023-05 (table) | 2023-07-07 | long | Derivate 17. Mai VIX Future --> VIX Aug 16 | USD | 21.65 | – | – | left the table, no market data |
| 2023-02-03 | 2023-06-27 | long | Alphabet Inc. | USD | 107.56 | 117.08 | +8.8% | stop hit |
| 2023-01-27 | 2023-06-14 | short | Etsy Inc. | USD | 133.96 | 94.00 | +29.8% | stop hit |
| 2023-05-04 | 2023-06-07 | short | Ford Motor Co. | USD | 11.80 | 13.02 | -10.3% | stop hit |
| 2023-04 (table) | 2023-05-08 | short | iShares EURO STOXX Banks 30-15 UCITS ETF | EUR | 9.78 | 10.14 | -3.7% | left the table, no reason given |
| 2022-08-10 | 2023-04-13 | long | Tencent Holdings Ltd. | EUR | 33.55 | 42.00 | +25.2% | stop hit |
| 2020-07 (table) | 2023-04-07 | long | Media and Games Invest SE | EUR | 1.85 | – | – | left the table, no market data |
| 2020-07 (table) | 2023-03-15 | long | VolitionRX Ltd ¹ | USD | 3.69 | 1.54 | -58.3% | closed by update |
| 2022-09-20 | 2023-03-09 | long | Rio Tinto PLC | GBp | 4,785.50 | 5,781.84 | +20.8% | stop hit |
| 2023-02-09 | 2023-03-07 | long | Global Medical REIT Inc. ¹ | USD | 10.86 | 9.89 | -9.0% | stop hit |
| 2023-02-09 | 2023-03-07 | long | Sabra Health Care REIT Inc. | USD | 12.98 | 11.95 | -7.9% | stop hit |
| 2023-02-03 | 2023-03-07 | long | Amazon.com Inc. | USD | 108.03 | 94.06 | -12.9% | stop hit |
| 2023-01-31 | 2023-03-07 | long | Gerdau SA ¹ | USD | 6.54 | 5.54 | -15.3% | stop hit |
| 2023-01-31 | 2023-02-23 | long | Medical Properties Trust Inc. | USD | 12.75 | 11.60 | -9.0% | stop hit |
| 2022-12-01 | 2023-02-08 | short | iShares STOXX Europe 600 UCITS ETF (DE) | EUR | 44.00 | 45.42 | -3.2% | left the table, no reason given |
| 2022-12 (table) | 2023-02-08 | short | HSBC Hang Seng Tech UCITS ETF | EUR | 7.36 | 5.56 | +24.4% | left the table, no reason given |
| 2022-12 (table) | 2023-02-08 | long | Alibaba Group Holding Ltd | EUR | 77.62 | 97.96 | +26.2% | left the table, no reason given |
| 2022-11-04 | 2023-02-08 | short | Prudential Financial Inc. | USD | 105.06 | 106.00 | -0.9% | stop hit |
| 2022-12-20 | 2023-02-07 | short | Wingstop Inc. | USD | 147.52 | 163.42 | -10.8% | stop hit |
| 2022-12-20 | 2023-01-13 | short | Publicis Groupe S.A. | EUR | 58.68 | 62.74 | -6.9% | stop hit |
| 2022-12-06 | 2023-01-10 | short | Rheinmetall AG | EUR | 193.10 | 215.00 | -11.3% | stop hit |
| 2022-11-17 | 2023-01-09 | short | Wertzerstörer Deutsche Bank AG | EUR | 10.10 | 11.60 | -14.9% | stop hit |
| 2022-09-19 | 2022-12-20 | short | Wertzerstörer Commerzbank AG | EUR | 7.98 | 8.70 | -9.0% | stop hit |
| 2022-08-10 | 2022-12-08 | long | Alibaba Group Holding Ltd | EUR | 72.65 | 89.57 | +23.3% | left the table, no reason given |
| 2021-07-27 | 2022-12-08 | short | HSBC Hang Seng Tech UCITS ETF | EUR | 7.36 | 5.61 | +23.8% | left the table, no reason given |
| 2022-08-22 | 2022-12-01 | short | Nasdaq Inc | USD | 59.72 | 68.49 | -14.7% | closed by update |
| 2022-05-09 | 2022-12-01 | short | Visteon Corp | USD | 122.25 | 148.14 | -21.2% | closed by update |
| 2020-05-01 | 2022-12-01 | short | SPDR Russell 2000 US Small ETF | GBP | 46.13 | 44.03 | +4.5% | closed by update |
| 2020-03-30 | 2022-12-01 | short | Xtrackers MSCI Europe Small Cap | EUR | 45.13 | 51.07 | -13.2% | closed by update |
| 2022-08-22 | 2022-11-30 | short | Tesla Inc | USD | 285.50 | 190.00 | +33.5% | stop hit |
| 2022-09 (table) | 2022-10-06 | short | VIX–Mini–Future |  | 23.70 | – | – | left the table, no market data |
| 2022-01-25 | 2022-10-04 | short | Prudential PLC | GBp | 1,255.00 | 940.00 | +25.1% | stop hit |
| 2021-10-22 | 2022-10-04 | short | Alphatec Holdings Inc | USD | 9.20 | 9.31 | -1.2% | stop hit |
| 2022-06-07 | 2022-09-30 | long | Xtrackers FTSE Vietnam Swap UCITS ETF | EUR | 34.06 | 29.87 | -12.3% | stop hit |
| 2022-04-05 | 2022-09-29 | short | GameStop Corp | USD | 34.98 | 27.50 | +21.4% | stop hit |
| 2022-08-17 | 2022-09-28 | short | Iron Mountain Inc | USD | 54.75 | 45.00 | +17.8% | stop hit |
| 2022-06-14 | 2022-09-28 | short | AeroVironment Inc | USD | 96.32 | 86.60 | +10.1% | stop hit |
| 2022-04-21 | 2022-09-07 | short | Healthpeak Properties Inc | USD | 35.64 | 26.79 | +24.8% | left the table, no reason given |
| 2022-04-06 | 2022-09-07 | short | Deutsche Bank AG | EUR | 11.39 | 8.20 | +28.1% | left the table, no reason given |
| 2021-11-11 | 2022-09-07 | long | Fu Shou Yuan International Group Ltd | HKD | 5.95 | – | – | left the table, no market data |
| 2021-02 (table) | 2022-09-07 | long | Platin (physisch) | USD | 1,035.56 | – | – | left the table, no market data |
| 2020-05-29 | 2022-09-07 | short | Ströer SE & Co KGaA | EUR | 71.20 | 40.88 | +42.6% | left the table, no reason given |
| 2020-04-15 | 2022-09-01 | long | iShares Gold Producers ETF | EUR | 13.98 | 9.93 | -29.0% | closed by update |
| 2022-03-01 | 2022-08-29 | long | Universal Music Group NV | EUR | 20.66 | 19.97 | -3.4% | stop hit |
| 2022-07-29 | 2022-08-22 | long | Adobe Inc | USD | 404.06 | 416.02 | +3.0% | stop hit |
| 2022-06-02 | 2022-08-22 | long | Cameco Corp | CAD | 32.65 | 28.96 | -11.3% | stop hit |
| 2022-05-17 | 2022-08-22 | long | The Walt Disney Co | USD | 107.28 | 117.70 | +9.7% | stop hit |
| 2022-07-28 | 2022-08-10 | long | GSK PLC | GBp | 1,745.00 | 1,599.99 | -8.3% | stop hit |
| 2022-06-14 | 2022-08-05 | short | Dycom Industries Inc | USD | 90.82 | 104.65 | -15.2% | left the table, no reason given |
| 2022-06-13 | 2022-08-05 | short | Commerzbank AG | EUR | 7.69 | 7.24 | +5.8% | left the table, no reason given |
| 2022-04-05 | 2022-08-05 | short | Avis Budget Group Inc | USD | 272.04 | 184.12 | +32.3% | left the table, no reason given |
| 2021-11-30 | 2022-08-05 | short | Simon Property Group Inc | USD | 152.85 | 106.51 | +30.3% | left the table, no reason given |
| 2021-08 (table) | 2022-08-05 | long | Pershing Square Tontine Holding | USD | 21.73 | – | – | left the table, no market data |
| 2022-03-11 | 2022-08-02 | short | Kratos Defense & Security Solutions Inc | USD | 18.83 | 15.60 | +17.1% | stop hit |
| 2022-06-02 | 2022-07-08 | long | First Majestic Silver Corp | USD | 9.03 | 7.07 | -21.8% | left the table, no reason given |
| 2022-05-17 | 2022-07-08 | short | Duolingo Inc | USD | 82.44 | 110.00 | -33.4% | stop hit |
| 2021-01-19 | 2022-07-08 | long | Newmont Mining Corp | USD | 61.95 | 59.36 | -4.2% | left the table, no reason given |
| 2022-03-16 | 2022-07-06 | long | Fraport AG | EUR | 53.18 | 39.00 | -26.7% | stop hit |
| 2021-07 (table) | 2022-07-05 | long | Hochtief AG | EUR | 65.18 | 45.27 | -30.6% | closed by update |
| 2020-10 (table) | 2022-07-05 | long | E.ON SE | EUR | 9.41 | 7.92 | -15.9% | closed by update |
| 2021-04 (table) | 2022-06-22 | long | Market Access Jim Rogers Intl. Commodity ETF | EUR | 18.14 | 31.38 | +73.0% | stop hit |
| 2021-02-11 | 2022-06-14 | long | Lockheed Martin Corp | USD | 341.95 | 413.01 | +20.8% | stop hit |
| 2022-04-20 | 2022-06-13 | long | Intel Corp | USD | 48.22 | 38.00 | -21.2% | stop hit |
| 2021-09-02 | 2022-06-13 | long | Sprott Physical Uranium Trust | CAD | 13.04 | 14.91 | +14.3% | stop hit |
| 2021-06-18 | 2022-06-10 | long | Teck Resources Ltd | CAD | 25.31 | 53.45 | +111.2% | stop hit |
| 2021-09 (table) | 2022-06-08 | short | Oatly Group AB ¹ | USD | 16.38 | 4.40 | +73.1% | stop hit |
| 2022-04-05 | 2022-06-02 | short | Tesla Inc ¹ | USD | 1,115.77 | 780.03 | +30.1% | stop hit |
| 2020-05-24 | 2022-06-01 | long | Santhera Pharmaceuticals Holding ¹ | CHF | 8.35 | 1.35 | -83.8% | closed by update |
| 2021-11 (table) | 2022-05-30 | short | Global Fashion Group SA | EUR | 8.33 | 2.10 | +74.8% | stop hit |
| 2022-02-02 | 2022-05-09 | long | Euronext NV | EUR | 88.10 | 70.00 | -20.5% | stop hit |
| 2021-12-21 | 2022-05-09 | long | Microsoft Corp | USD | 325.60 | 265.01 | -18.6% | stop hit |
| 2022-04 (table) | 2022-05-06 | short | VIX Mini Future | USD | 20.50 | – | – | left the table, no market data |
| 2021-05 (table) | 2022-04-26 | long | Meta Platforms Inc | USD | 209.33 | 180.94 | -13.6% | closed by update |
| 2022-04-05 | 2022-04-21 | long | Alibaba Group Holding Ltd | EUR | 101.60 | 81.00 | -20.3% | stop hit |
| 2022-02-22 | 2022-04-06 | short | Matterport Inc. | USD | 6.34 | – | – | left the table, no market data |
| 2021-10-05 | 2022-04-06 | short | CureVac N.V. | USD | 44.58 | – | – | left the table, no market data |
| 2021-01-24 | 2022-04-06 | short | Deutsche EuroShop AG | EUR | 16.15 | 15.76 | +2.4% | left the table, no reason given |
| 2020-11-11 | 2022-03-11 | long | Tencent Holdings Ltd. | EUR | 56.71 | 42.00 | -25.9% | stop hit |
| 2022-02 (table) | 2022-03-07 | long | Carbon Streaming Corp. | CAD | 13.25 | 8.63 | -34.9% | left the table, no reason given |
| 2021-11-11 | 2022-03-07 | short | Visteon Corp. | USD | 119.50 | 97.58 | +18.3% | left the table, no reason given |
| 2021-10-15 | 2022-03-07 | short | Adler Group S.A. | EUR | 11.61 | 11.23 | +3.3% | left the table, no reason given |
| 2021-06 (table) | 2022-03-07 | short | SeaWorld Entertainment Inc. | USD | 62.12 | 57.81 | +6.9% | left the table, no reason given |
| 2021-01-24 | 2022-03-07 | long | China Railway Group Ltd. | HKD | 3.70 | 4.50 | +21.6% | left the table, no reason given |
| 2022-02-01 | 2022-02-18 | long | Coinbase Global Inc. | USD | 198.56 | 189.17 | -4.7% | closed by update |
| 2022-02-01 | 2022-02-18 | long | Roblox Corporation | USD | 66.90 | 50.00 | -25.3% | stop hit |
| 2021-11-29 | 2022-02-07 | short | American Airlines Group Inc. | USD | 17.95 | 17.28 | +3.7% | left the table, no reason given |
| 2021-11 (table) | 2022-02-07 | long | Sakai Trading Co Ltd. | JPY | 2,330.00 | – | – | left the table, no market data |
| 2021-08-16 | 2022-02-07 | long | Carbon Streaming Corp. | CAD | 13.25 | 13.38 | +1.0% | left the table, no reason given |
| 2021-02-23 | 2022-02-07 | long | China Water Affairs Group Ltd. | HKD | 6.00 | 9.52 | +58.7% | left the table, no reason given |
| 2021-02 (table) | 2022-02-07 | short | Deutsche Bank AG | EUR | 9.51 | 13.70 | -44.0% | left the table, no reason given |
| 2020-12 (table) | 2022-02-07 | short | VIX Mini Future | USD | 17.42 | – | – | left the table, no market data |
| 2020-10 (table) | 2022-02-02 | long | Electronic Arts Inc. | EUR | 110.50 | – | – | closed by update |
| 2022-01-05 | 2022-02-01 | short | Eventbrite Inc. | USD | 17.54 | – | – | closed by update |
| 2021-11 (table) | 2022-02-01 | long | Contec Co Ltd. | JPY | 1,953.00 | – | – | closed by update |
| 2021-02 (table) | 2022-02-01 | long | Unilever PLC ¹ | EUR | 49.51 | 45.53 | -8.0% | closed by update |
| 2021-12 (table) | 2022-01-31 | long | Ansell Ltd. | AUD | 32.01 | 25.00 | -21.9% | stop hit |
| 2020-09-21 | 2022-01-28 | long | First Majestic Silver Corp. | USD | 10.44 | 9.47 | -9.3% | stop hit |
| 2021-06-25 | 2022-01-12 | short | Reconnaissance Energy ­ Africa Ltd. | CAD | 12.47 | 7.00 | +43.9% | stop hit |
| 2021-02-01 | 2022-01-11 | short | iShares STOXX Europe 600 Insurance ETF | EUR | 26.85 | 34.00 | -26.6% | stop hit |
| 2021-12-06 | 2022-01-04 | short | Ford Motor Corp. | USD | 19.22 | 22.52 | -17.2% | stop hit |
| 2021-09 (table) | 2021-12-16 | long | ASOS PLC | GBp | 3,985.00 | 2,139.95 | -46.3% | stop hit |
| 2020-03-02 | 2021-12-14 | long | National Kazatomprom JSC | USD | 14.00 | 36.00 | +157.1% | stop hit |
| 2021-11 (table) | 2021-12-06 | long | Shinoken Group | JPY | 1,170.00 | – | – | left the table, no market data |
| 2021-08-20 | 2021-12-06 | short | Krispy Kreme Inc. | USD | 14.61 | 15.73 | -7.7% | left the table, no reason given |
| 2021-04 (table) | 2021-12-06 | long | 2U Inc. | USD | 38.67 | – | – | left the table, no market data |
| 2020-03-02 | 2021-12-06 | long | Cameco Corp. | CAD | 14.36 | 27.00 | +88.0% | stop hit |
| 2021-06 (table) | 2021-11-26 | long | Dollar Tree Inc. | USD | 103.68 | 142.00 | +37.0% | stop hit |
| 2020-11-11 | 2021-11-26 | long | Alibaba Group | EUR | 199.64 | 118.01 | -40.9% | stop hit |
| 2020-10-18 | 2021-11-26 | long | Fortuna Silver Mines Inc. | CAD | 9.08 | 4.50 | -50.4% | stop hit |
| 2021-10-13 | 2021-11-23 | short | BioNTech SE | USD | 247.07 | 325.69 | -31.8% | stop hit |
| 2021-10-05 | 2021-11-23 | long | CRISPR Therapeutics AG | USD | 102.98 | 79.99 | -22.3% | stop hit |
| 2020-10-22 | 2021-11-11 | short | Blackrock Debt Strategies FD | USD | 10.15 | 11.85 | -16.8% | stop hit |
| 2021-06 (table) | 2021-11-05 | long | Aeroflot PJSC |  | 66.66 | – | – | left the table, no market data |
| 2020-07 (table) | 2021-11-05 | long | Media and Games Invest Anleihe |  | 98.93 | – | – | left the table, no market data |
| 2020-03-30 | 2021-11-05 | long | Tyson Foods Inc. | USD | 59.83 | 81.56 | +36.3% | left the table, no reason given |
| 2021-10 (table) | 2021-10-22 | long | Aurizon Holdings Ltd | AUD | 3.82 | 3.65 | -4.5% | closed by update |
| 2021-06 (table) | 2021-10-06 | short | United Airlines Holdings Inc. | USD | 54.75 | 50.22 | +8.3% | left the table, no reason given |
| 2020-10-26 | 2021-10-06 | long | SAP SE | EUR | 99.30 | 116.30 | +17.1% | left the table, no reason given |
| 2020-10-22 | 2021-10-06 | short | China Evergrande Group | HKD | 16.12 | – | – | left the table, no market data |
| 2021-05 (table) | 2021-10-05 | short | Tesla Inc. ¹ | USD | 699.73 | 784.82 | -12.2% | stop hit |
| 2021-08 (table) | 2021-09-27 | short | easyJet PLC | GBp | 944.20 | 695.03 | +26.4% | stop hit |
| 2021-08 (table) | 2021-09-20 | short | TUI AG | EUR | 4.16 | – | – | closed by update |
| 2020-11-23 | 2021-09-07 | long | MTU Aero Engines AG | EUR | 196.50 | 192.75 | -1.9% | left the table, no reason given |
| 2021-05 (table) | 2021-08-30 | short | C3.AI Inc. | USD | 60.01 | 52.00 | +13.3% | stop hit |
| 2020-11-05 | 2021-08-06 | long | Magellan Midstream Partners | USD | 35.87 | – | – | left the table, no market data |
| 2020-03-30 | 2021-08-06 | long | WisdomTree Coffee ETC | EUR | 0.6800 | – | – | left the table, no market data |
| 2021-02-23 | 2021-08-05 | short | DocuSign Inc. | USD | 230.00 | 301.99 | -31.3% | stop hit |
| 2021-06-18 | 2021-07-28 | short | Gaotu Techedu Inc. | USD | 13.52 | 3.00 | +77.8% | stop hit |
| 2020-09-14 | 2021-06-18 | long | WisdomTree Lean Hogs ETC | EUR | 0.2600 | – | – | closed by update |
| 2021-04 (table) | 2021-05-28 | short | Appian Corp. | USD | 161.35 | 93.00 | +42.4% | stop hit |
| 2020-11-05 | 2021-05-12 | short | Geo Group Inc. | USD | 8.36 | 6.06 | +27.5% | closed by update |
| 2021-04 (table) | 2021-05-06 | short | Avis Budget Group Inc. | USD | 62.21 | 83.91 | -34.9% | left the table, no reason given |
| 2020-09-04 | 2021-04-16 | short | iShares US Property Yield ETF | USD | 24.72 | 30.19 | -22.1% | stop hit |
| 2020-08-12 | 2021-03-17 | long | WM Company FX Fixing Mini Future EUR/USD | EUR | 36.20 | – | – | closed by update |
| 2020-07 (table) | 2021-02-08 | long | Raytheon Technologies Inc. | USD | 62.30 | 72.49 | +16.4% | left the table, no reason given |
| 2020-11-03 | 2021-01-28 | long | Airbus SE | EUR | 65.42 | 83.15 | +27.1% | stop hit |
| 2020-07-22 | 2021-01-28 | long | Xtrackers FTSE Vietnam ETF | EUR | 23.76 | 28.50 | +19.9% | stop hit |
| 2020-12 (table) | 2021-01-27 | short | Avis Budget Group Inc. | USD | 36.70 | 48.15 | -31.2% | stop hit |
| 2020-11-10 | 2021-01-25 | short | Penumbra Inc. | USD | 202.00 | 255.00 | -26.2% | stop hit |
| 2020-09-04 | 2021-01-14 | short | Ford Motor Co | USD | 7.02 | 10.15 | -44.6% | stop hit |
| 2020-11-09 | 2021-01-12 | short | AMC Entertainment Holdings ¹ | USD | 3.44 | 2.32 | +32.6% | stopped out, as he reports |
| 2020-10-28 | 2020-12-17 | short | RCI HOSPITALITY HOLDINGS INC | USD | 23.70 | 33.00 | -39.2% | stop hit |
| 2020-07-01 | 2020-12-08 | long | iPath Series S&P 500 VIX ETN ¹ | USD | 26.62 | 16.59 | -37.7% | left the table, no reason given |
| 2020-03-16 | 2020-12-08 | long | WisdomTree Metal Securities | EUR | 136.19 | – | – | left the table, no market data |
| 2020-10-22 | 2020-12-07 | short | ISHARES US REGIONAL BANKS ET | USD | 37.52 | 44.14 | -17.6% | stop hit |
| 2020-11 (table) | 2020-11-25 | short | Atrium European Real Estate | EUR | 2.22 | – | – | closed by update |
| 2020-10-22 | 2020-11-18 | short | Workhorse Group Inc. ¹ | USD | 19.00 | 23.50 | -23.7% | stop hit |
| 2020-06-25 | 2020-11-18 | long | Amerisourcebergen Corp. | USD | 99.38 | 104.00 | +4.7% | stop hit |
| 2020-11-03 | 2020-11-12 | short | Purple Innovation Inc. ¹ | USD | 28.64 | 27.00 | +5.7% | stop hit |
| 2020-10-18 | 2020-11-12 | long | Fraport AG | EUR | 32.46 | 43.00 | +32.5% | stop hit |
| 2020-10-05 | 2020-11-11 | short | ElringKlinger AG | EUR | 7.20 | 10.60 | -47.2% | stop hit |
| 2020-08-14 | 2020-11-11 | long | Intel Corp. | USD | 48.73 | 46.35 | -4.9% | closed by update |
| 2020-05-29 | 2020-11-11 | short | iShares PHLX Semiconductor ETF ¹ | USD | 274.05 | 340.97 | -24.4% | closed by update |
| 2020-03-02 | 2020-11-11 | long | Pfizer Inc. ¹ | USD | 35.25 | 38.05 | +7.9% | stop hit |
| 2020-10-26 | 2020-11-10 | long | CD Projekt S.A. | EUR | 80.20 | 80.00 | -0.2% | stop hit |
| 2020-10-22 | 2020-11-09 | short | Simon Property Group Inc. | USD | 64.35 | 77.00 | -19.7% | stop hit |
| 2020-08-26 | 2020-11-09 | short | Faurecia SE | EUR | 36.50 | 34.00 | +6.8% | stop hit |
| 2020-04-15 | 2020-11-09 | short | Deutsche Bank AG | EUR | 8.38 | 9.00 | -7.4% | stop hit |
| 2020-08-26 | 2020-11-06 | long | WisdomTree Corn | EUR | 0.5300 | – | – | left the table, no market data |
| 2020-07-15 | 2020-11-06 | short | Rheinmetall AG | EUR | 79.96 | 67.28 | +15.9% | left the table, no reason given |
| 2020-06-20 | 2020-11-06 | long | Catabasis Pharmaceuticals Inc. | USD | 7.49 | – | – | left the table, no market data |
| 2020-03-30 | 2020-11-06 | long | WisdomTree Sugar | EUR | 5.34 | – | – | left the table, no market data |
| 2020-08-05 | 2020-11-04 | short | iShares Eur Insurance | EUR | 25.12 | 23.15 | +7.8% | stop hit |
| 2020-06-25 | 2020-11-03 | short | Macerich Co. | USD | 7.83 | 7.25 | +7.4% | stop hit |
| 2020-06-25 | 2020-10-26 | long | Anheuser-Busch Inbev SA/NV | EUR | 44.66 | 47.84 | +7.1% | closed by update |
| 2020-07-15 | 2020-10-23 | short | Mattel Inc. | USD | 10.64 | 13.85 | -30.2% | stop hit |
| 2020-09-03 | 2020-10-13 | long | Dufry AG | CHF | 29.11 | 32.75 | +12.5% | stop hit |
| 2020-07-22 | 2020-10-07 | long | Bear Creek Mining Corp. | CAD | 3.68 | – | – | left the table, no market data |
| 2020-07-22 | 2020-10-07 | long | Sabina Gold & Silver | CAD | 2.18 | – | – | left the table, no market data |
| 2020-06-25 | 2020-09-09 | long | Booking Holdings Inc. ¹ | USD | 1,584.24 | 1,831.86 | +15.6% | stop hit |
| 2020-08 (table) | 2020-09-07 | long | DBS Group Holdings LTD ¹ | SGD | 22.10 | 20.72 | -6.2% | left the table, no reason given |
| 2020-07-22 | 2020-09-07 | long | Hyundai Motor Company | EUR | 23.70 | – | – | left the table, no market data |
| 2020-07 (table) | 2020-09-07 | long | Alibaba Group Holding Ltd. | HKD | 211.00 | 265.61 | +25.9% | left the table, no reason given |
| 2020-06-25 | 2020-09-04 | long | Check Point Software Technologies Ltd. | USD | 105.18 | 122.75 | +16.7% | stop hit |
| 2020-07-22 | 2020-09-03 | short | Restaurant Group plc | GBP | 0.5300 | – | – | closed by update |
| 2020-05-29 | 2020-09-03 | short | Deutsche Wohnen SE | EUR | 40.34 | 46.20 | -14.5% | closed by update |
| 2020-06-20 | 2020-08-27 | long | Mini-Future Short Open End WTI Crude Oil Future | EUR | 29.96 | – | – | closed by update |
| 2020-05-29 | 2020-08-27 | short | International Paper Co. ¹ | USD | 35.17 | 36.60 | -4.1% | closed by update |
| 2020-07-22 | 2020-08-19 | short | Traton SE | EUR | 18.68 | 17.09 | +8.5% | stop hit |
| 2020-06-25 | 2020-08-11 | short | Dürr AG | EUR | 22.76 | 26.96 | -18.4% | closed by update |
| 2020-06-25 | 2020-08-11 | short | Hess Corp. | USD | 49.70 | – | – | closed by update |
| 2020-05-29 | 2020-08-11 | long | China Mobile Ltd. (ADR) | USD | 34.76 | 36.37 | +4.6% | closed by update |
| 2020-07 (table) | 2020-08-05 | long | Baidu Inc. ADR | USD | 105.82 | 125.85 | +18.9% | left the table, no reason given |
| 2020-07 (table) | 2020-08-05 | short | Snap Inc. | USD | 21.23 | 21.70 | -2.2% | left the table, no reason given |
| 2020-05-24 | 2020-08-05 | short | Exact Sciences Corp. | USD | 84.87 | – | – | left the table, no market data |
| 2020-03-13 | 2020-07-30 | long | First Majestic Silver | USD | 7.70 | 13.15 | +70.7% | stop hit |
| 2020-05-24 | 2020-07-27 | long | Trupanion Inc. | USD | 33.71 | 49.60 | +47.1% | stop hit |
| 2020-06-25 | 2020-07-26 | long | Carnival Corporation & plc | GBP | 989.81 | – | – | closed by update |
| 2020-07 (table) | 2020-07-24 | long | ZKB Silver ETF Inh. AA EO | EUR | 132.37 | – | – | closed by update |
| 2020-07 (table) | 2020-07-24 | long | Wisdom Tree Copper ETF | USD | 23.85 | 26.20 | +9.8% | closed by update |
| 2020-07-01 | 2020-07-24 | short | iShares Core € Govt Bond UCITS ETF | EUR | 131.70 | 132.61 | -0.7% | closed by update |
| 2020-07 (table) | 2020-07-24 | short | PeptiDream Inc. | JPY | 4,800.00 | 4,520.16 | +5.8% | closed by update |
| 2020-07 (table) | 2020-07-24 | long | Gamigo AG | EUR | 100.00 | – | – | closed by update |
| 2020-07 (table) | 2020-07-24 | long | Silber (1 Feinunze) physisch | USD | 14.74 | – | – | closed by update |
| 2020-07 (table) | 2020-07-24 | long | Gold (1/10 Feinunze) physisch | USD | 1,343.20 | – | – | closed by update |
| 2020-06-25 | 2020-07-24 | short | Deere & Co. | USD | 154.45 | 175.35 | -13.5% | closed by update |
| 2020-06-05 | 2020-07-24 | short | Sarepta Therapeutics Inc. | USD | 150.26 | 158.63 | -5.6% | closed by update |
| 2020-05-29 | 2020-07-24 | short | Zalando SE | EUR | 65.10 | 63.52 | +2.4% | closed by update |
| 2020-05-24 | 2020-07-24 | long | Baudax Bio Inc. ¹ | USD | 4.35 | 3.30 | -24.1% | closed by update |
| 2020-04-21 | 2020-07-24 | short | CarMax Inc. | USD | 89.31 | 97.46 | -9.1% | closed by update |
| 2020-03-25 | 2020-07-24 | long | WisdomTree Physical Platinum | USD | 74.48 | 86.01 | +15.5% | closed by update |
| 2020-03-24 | 2020-07-24 | short | iShares € Corp Bonds BBB-BB UCITS EFT | EUR | 4.80 | 5.15 | -7.3% | closed by update |
| 2020-06-25 | 2020-07-22 | short | Home SE | EUR | 6.95 | – | – | closed by update |
| 2020-06-25 | 2020-07-22 | long | Dalata Hotel Group PLC | GBP | 270.12 | – | – | closed by update |
| 2020-04-15 | 2020-07-21 | short | Ferrari N.V. | USD | 170.00 | 182.15 | -7.2% | stop hit |
| 2020-06-25 | 2020-07-17 | short | Westwing Group | EUR | 7.61 | 10.20 | -34.0% | stop hit |
| 2020-06-25 | 2020-07-15 | short | Cineworld Group PLC | GBP | 66.10 | – | – | closed by update |
| 2020-06-05 | 2020-07-15 | long | Cheesecake Factory Inc. | USD | 29.00 | 23.27 | -19.8% | closed by update |
| 2020-05-29 | 2020-07-15 | short | Daimler | EUR | 36.03 | – | – | closed by update |
| 2020-06-20 | 2020-07-13 | short | Xtrackers CSI Swap UCITS ETF | EUR | 11.39 | 13.82 | -21.3% | stop hit |
| 2020-05-24 | 2020-07-13 | short | Herbalife Nutrition Ltd. | USD | 42.16 | 49.50 | -17.4% | stop hit |
| 2020-06-05 | 2020-07-10 | short | Camping World Holdings Inc. | USD | 24.55 | 30.30 | -23.4% | stop hit |
| 2020-06-03 | 2020-07-09 | long | SL Green Realty Corp. ¹ | USD | 47.94 | 45.82 | -4.4% | stop hit |
| 2020-06-05 | 2020-07-08 | short | Peloton Interactive Inc. | USD | 47.77 | 62.50 | -30.8% | stop hit |

¹ A share split or spin-off after the trade: the price is shown on the basis of his entry price. trades.csv keeps the market's price on today's basis.

</details>
<!-- track-record:end -->

## The pipeline

| Step | What it does | Where |
|---|---|---|
| 1. Capture | Save what the provider publishes (posts, monthly issues) from the logged-in member area | `sources/<provider>/capture.js` |
| 2. Parse | Turn posts into trade events (open, add, reduce, close, stop change) and issues into portfolio snapshots | `sources/<provider>/parse_*.py` |
| 3. Prices | Find each instrument's listing (by ISIN) and cache daily prices | `signal_audit_and_copy/prices.py`, `scripts/fetch_prices.py` |
| 4. Track record | One row per trade: opened, closed, entry, exit, return; every entry and every printed price checked against the market | `sources/<provider>/build_trades.py` |
| 5. Broker (planned) | Send the same orders to a broker account, dry-run first | `signal_audit_and_copy/broker/` (not built yet) |

## What is in git, and what is not

Besides the code, the repository holds the track record (`data/homm/derived/`: the
trade list, the price checks, the summary) and the price cache (`data/prices/`), so a clone can rebuild the trades
and the summary without downloading anything (`build_trades.py --offline`, then `summarize.py`). Not in git:

- the provider's own material, `data/homm/raw` (the monthly issues and the posts): it stays on the external disk;
- the login: `.env`, the browser profile `data/homm/browser/` with its cookies, the course link
  `data/homm/course_url.txt` and Yahoo's session cache `data/prices/yfinance-cache/`;
- `.venv/` and the temporary files in `data/tmp/`.

To continue on another machine: clone, build `.venv` as below, plug in the external disk (same path, so
`data/homm/raw` finds the backup) or point `data/homm/raw` at a copy of it, and log in once more.

## Running it

```bash
python3.14 -m venv .venv && .venv/bin/pip install -r requirements.txt
# data/homm/raw -> the provider's saved posts and issues (see sources/homm/capture.js)
.venv/bin/python -I sources/homm/auto_capture.py --login --url <course link>   # once: you log in yourself
scripts/update_homm.sh                              # new lessons, then every step below, in one go
```

The capture runs `capture.js` in a browser that keeps its own login (`data/homm/browser/`, git-ignored). Nobody
types or stores a password: you log in once in the window `--login` opens, and the site's login cookie is reused
until the site ends the session; then the update stops with exit code 2, shows a note on the Mac's screen and asks
for `--login` again. The site's cookies are also kept in `data/homm/browser/site_cookies.json` (readable only by
you), because Chrome drops cookies that last only until the browser closes. `--login` lists how long the cookies
it got are meant to last (names and dates, never the values) and checks that the login holds without a window.

To have `--login` fill in your e-mail and password (you still click "Anmelden" yourself), save them once in the
Mac's Keychain:

```bash
security add-generic-password -s boersenbrief-homm-longshort -a "<your e-mail>" -w
```

With `-w` at the end it asks for the password, so the password never shows on screen or lands in the shell
history. To change it later, run the same command with `-U` added; to remove it:
`security delete-generic-password -s boersenbrief-homm-longshort`. Only `--login`, which you start yourself,
reads it; the unattended runs never do.

Or write them into `.env` (a copy of `.env.example`; git-ignored, readable only by you), as
`BOERSENBRIEF_EMAIL=` and `BOERSENBRIEF_PASSWORD=`. `--login` looks there first, then in the Keychain. A `.env`
is plain text, so anyone who has the disk can read it; the Keychain keeps the password encrypted. The steps
one by one:

```bash
.venv/bin/python sources/homm/parse_updates.py      # posts  -> data/homm/derived/events.csv
.venv/bin/python sources/homm/parse_issues.py       # issues -> data/homm/derived/portfolio_snapshots.csv
.venv/bin/python -I scripts/fetch_prices.py         # symbols and daily prices -> data/prices/
.venv/bin/python -I sources/homm/build_trades.py    # -> listings.csv, trades.csv, snapshot_checks.csv
.venv/bin/python -I sources/homm/summarize.py       # -> track_record.md
```

yfinance is pinned to 1.6.0 and Python to 3.14: with 1.8.0, or with curl_cffi on Python 3.15, price requests failed
on this machine. `signal_audit_and_copy/prices.py` also hands curl the Yahoo addresses from the system resolver, because
curl_cffi's own name lookup fails intermittently.

## How a track record is checked

- **Listings first:** an ISIN can trade in several places and currencies, and a provider may quote the US share of
  a Hong Kong company, or print pence under a "GBP" heading. Each instrument, per currency its table names, gets the
  listing whose prices match the printed ones: the ISIN's own, another of its listings, one found by name, the same
  one with the unit or currency corrected, or one with a fixed ratio (an ADR that stands for 5 shares). When none
  matches, the instrument gets no market prices rather than wrong ones. `listings.csv` lists every choice and what
  was tried.
- **Entries:** the provider's stated entry price must lie within the market's range on the day the trade was
  announced (or the next trading day, for an announcement after the close).
- **Marks:** every "current price" a monthly table prints is compared with the market close on the table's date.
- **Exits:** a closing post gives the date (and the price, when the post reports the fill afterwards); else the
  first day the market crossed the stop in force that day, as his posts set it and as his posts and tables took it
  away. A position that leaves the table without either is priced at the market close on the next table's date and
  marked "left the table, no reason given"; the results with a known exit are also shown on their own.
- **Returns** are recomputed from entry to exit. Costs, dividends, fees and position sizes are not modelled yet,
  so they are per-trade returns, not a portfolio return.

Nothing here is investment advice.

## About this copy

This repository is a public copy of the project as of 21 December 2026, without its change history. Commit numbers mentioned in the documents refer to that history.
