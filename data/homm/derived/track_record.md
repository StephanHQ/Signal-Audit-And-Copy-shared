# Homm Long & Short Börsenbrief: track record, checked against market prices

Tables read: 2020-07 to 2026-10. 490 trades (250 long, 240 short): 442 closed, 48 still open in the latest table.

Returns are per trade, from the newsletter's own (averaged) entry price to the exit, in the currency of its table, before costs, dividends, fees and position sizes. They are not a portfolio return.

## What the newsletter reports itself

| issue | period | figure_pct | basis |
|---|---|---|---|
| 2018-05 | since the newsletter's launch (Nov 2017) | 7.3 | newsletter |
| 2018-05 | previous month | 1.09 | TRP |
| 2018-10 | since TRP launch 10.03.2018 | 13.45 | TRP |
| 2018-11 | since TRP launch 10.03.2018 | 16.0 | TRP |
| 2018-12 | since TRP launch 10.03.2018 | 14.06 | TRP |
| 2019-01 | since TRP launch 10.03.2018 | 17.63 | TRP |
| 2019-02 | since TRP launch 10.03.2018 | 20.39 | TRP |
| 2019-03 | since TRP launch 10.03.2018 | 23.83 | TRP |
| 2019-03 | annualised since March 2018 | 24.43 | TRP |
| 2019-04 | since the previous issue | 1.87 | TRP |
| 2019-06 | since TRP launch 10.03.2018 | 31.71 | TRP |
| 2019-07 | since the newsletter's launch (end 2017) | 37.0 | newsletter |
| 2019-08 | since the first issue (Nov 2017) | 41.6 | newsletter after costs |
| 2019-10 | since launch to 07.10.2019 | 40.0 | newsletter after costs |
| 2021-01 | a year over the 38 months from launch to the end of 2020 | 15.0 | newsletter after costs |
| 2022-07 | from the end of 2017 to May 2022 | 80.7 | TRP chart |
| 2023-02 | 2022 (with the AI portfolio at 11%) | 5.0 | TRP |
| 2026-10 | from Q3 2017 to Q3 2026 | 142.0 | newsletter chart |

After January 2021 the issues show the overall result only as a chart (a picture, read off here); the monthly tables give each position's own return. That is what is checked below.

## Which listing stands for each instrument

Before any check, every instrument (per currency its table names) gets the market listing whose prices match the ones he prints: the ISIN's own listing first, then its other listings, then one found by name, then a corrected unit or currency, then a fixed ratio (an ADR for 5 shares). An instrument no listing matches gets no market prices, so no wrong listing can make up a return. Details per instrument: listings.csv.

| listing | instruments | table rows |
|---|---|---|
| the ISIN's listing | 313 | 2758 |
| no listing matches his prices | 31 | 212 |
| no market data | 29 | 139 |
| found by name | 15 | 91 |
| a wrong unit or currency in the table | 5 | 21 |
| market prices x a fixed ratio | 3 | 12 |
| another listing of the ISIN | 1 | 8 |

## Check 1: the prices printed in the monthly tables

Every "current price" a table prints, next to the market close on the table's date: 2890 rows (2608 from tables that state their date; the others are dated the 8th of their month).

- within 1% of the market close: 85.8% (tables that state their date: 87.3%)
- within 3%: 96.9% (dated tables: 97.4%)

| verdict | rows |
|---|---|
| matches (within 3%) | 2801 |
| differs, while the months around it match | 76 |
| differs by the same ratio in the months around it (listing, currency or adjustment) | 12 |
| differs (no neighbouring months to compare) | 1 |

A difference that repeats by the same ratio over several months comes from the data, not the newsletter: another listing of the same company, a currency the table does not name, or old prices Yahoo rewrote after a spin-off. A difference in one month while the months around it match is worth a look; most are a few percent and fit a table taken a day before or after its stated date. The largest:

| issue | name | printed_price | market_close | diff_pct |
|---|---|---|---|---|
| 2026-03 | Simon Property Group | 64.77 | 192.83 | -66.41 |
| 2021-02 | VolitionRX Ltd. | 5.4 | 130.0 | -16.92 |
| 2021-02 | Santhera Pharmaceuticals | 3.2 | 38.4 | -16.67 |
| 2021-02 | GoldMoney Inc. | 3.66 | 21.55 | -15.08 |
| 2021-01 | GoldMoney Inc. | 3.2 | 14.3 | 11.89 |
| 2024-05 | The Walt Disney Co. | 117.36 | 105.44 | 11.31 |
| 2021-10 | Tencent Holdings Ltd. | 54.52 | 49.0 | 11.27 |
| 2021-10 | Alibaba Group | 136.4 | 124.2661 | 9.76 |

## Check 2: entry prices

The newsletter's entry price against the market's low-high range on the day the opening update went out and the next trading day (1% slack for rounding).

| result | trades |
|---|---|
| inside the day's range | 351 |
| no market data | 57 |
| no date | 40 |
| outside the day's range | 29 |
| averaged entry (opened before the updates, then added to) | 13 |

## Check 3: how trades ended

| exit | trades |
|---|---|
| stop hit (computed from prices) | 257 |
| closed by update | 66 |
| left the table; no update, no stop crossing found (price on the next table's date) | 66 |
| still open (latest market close) | 47 |
| left the table; no market data | 37 |
| stop hit after the latest table (computed from prices) | 13 |
| closed by update after the latest table | 2 |
| closed by update (stopped out on the day and at the price he reports) | 1 |

## Returns of closed trades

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

## Open trades (in the latest table, not ended since)

| group | trades | with a return | won | mean | median | best | worst |
|---|---|---|---|---|---|---|---|
| open | 48 | 47 | 83% | 21.7% | 16.8% | 110.3% | -70.6% |

## Largest winners and losers (closed)

| side | name | open_date | close_date | entry_avg_reported | exit_on_entry_basis | return_pct | exit_reason |
|---|---|---|---|---|---|---|---|
| long | National Kazatomprom JSC | 2020-03-02 | 2021-12-14 | 14.0 | 35.9996 | 157.14 | stop hit (computed from prices) |
| long | Teck Resources Ltd | 2021-06-18 | 2022-06-10 | 25.31 | 53.4497 | 111.18 | stop hit (computed from prices) |
| long | Broadcom Inc | 2025-04-08 | 2025-09-08 | 168.9 | 345.6539 | 104.65 | left the table; no update, no stop crossing found (price on the next table's date) |
| long | Cameco Corp. | 2020-03-02 | 2021-12-06 | 14.36 | 26.9997 | 88.02 | stop hit (computed from prices) |
| long | Oracle Corp | 2025-04-08 | 2025-08-19 | 132.29 | 241.0059 | 82.18 | stop hit (computed from prices) |
| long | Santhera Pharmaceuticals Holding | 2020-05-24 | 2022-06-01 | 8.35 | 1.3519 | -83.81 | closed by update |
| long | VolitionRX Ltd |  | 2023-03-15 | 3.69 | 1.5398 | -58.27 | closed by update |
| long | Federal Home Loan Mortgage Corporation | 2026-06-22 | 2026-10-14 | 5.99 | 2.9201 | -51.25 | closed by update after the latest table |
| long | Federal National Mortgage Association | 2026-06-22 | 2026-10-14 | 6.36 | 3.1501 | -50.47 | closed by update after the latest table |
| long | Fortuna Silver Mines Inc. | 2020-10-18 | 2021-11-26 | 9.08 | 4.5 | -50.44 | stop hit (computed from prices) |
