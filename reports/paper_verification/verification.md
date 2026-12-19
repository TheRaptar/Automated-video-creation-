# Paper-trading verification, 2026-12-19 (rehearsal window from 2026-01-02, NO real orders, NO broker)

| # | Test | Result |
|---|---|---|
| 1 | 1. Data and universe | **PASS** |
| 2 | 2. RSI(2) and 200-day average | **PASS** |
| 3 | 3. Stock selection and buy/sell signals | **PASS** |
| 4 | 4. Orders, fills, cash and positions versus an independent simulator | **PASS** |
| 5 | 5. Position sizing (10% cap, at most 10 positions, 2% of daily traded value) | **PASS** |
| 6 | 6. Account balance, cash, open positions, profit and loss | **PASS** |
| 7 | 7. Brokerage, STT, exchange charges, GST, stamp duty, DP charge | **PASS** |
| 8 | 8. Slippage | **PASS** |
| 9 | 9. Repeated runs, duplicate records, restatement detection | **PASS** |

## Evidence

### 1. Data and universe: PASS

499 of 500 current Nifty 500 members have prices; 452 have gap-free histories and form the verification panel; latest price date 2026-12-18; non-positive prices 0; dates unique and increasing

### 2. RSI(2) and 200-day average: PASS

independent recomputation over 210,715 stock-days: max RSI difference 0.00e+00, max 200-day average difference 4.55e-13, cells defined by only one method 0

### 3. Stock selection and buy/sell signals: PASS

engine and independent state machine disagree on 0 of 215,254 stock-days; 1,158 entry signals and 1,125 exit signals over the whole history; rule: RSI(2) < 10.0 and close above 200-day average and index above its 200-day average to enter; RSI(2) > 65.0 or below the average to exit

### 4. Orders, fills, cash and positions versus an independent simulator: PASS

185 closed trades in the engine, 185 in the independent simulator, 0 only in engine, 0 only in simulator; max daily account-value difference Rs 0.0000; open positions identical: True (10 held)

### 5. Position sizing (10% cap, at most 10 positions, 2% of daily traded value): PASS

largest position 10.03% of the previous close's account value (cap 10%, 0.5 point allowed for the fill price); most positions held at once 10 (cap 10); largest order 0.122% of 20-day average daily traded value (cap 2%)

### 6. Account balance, cash, open positions, profit and loss: PASS

account value rebuilt from the trade list differs from the engine by at most Rs 0.0000 on any day; closing cash Rs 22,422, open positions Rs 848,863, account Rs 871,285; profit and loss identity (closed net P&L -130,557 + open 2,846 - open-position buy charges 1,004) differs from account change by Rs 0.0000; lowest cash Rs 17,539

### 7. Brokerage, STT, exchange charges, GST, stamp duty, DP charge: PASS

recomputed charges for all 185 closed trades; largest difference Rs 0.000000; brokerage is Rs 0 for delivery; total charges paid Rs 40,661. Example LEMONTREE: buy value Rs 99,835.42 -> STT 99.84, exchange 2.97, SEBI 0.10, GST 0.55, stamp 14.98; sell value Rs 97,799.08 -> STT 97.80, exchange 2.90, SEBI 0.10, GST 0.54, DP 15.34; total 235.11 vs engine 235.11.

### 8. Slippage: PASS

every buy filled 5.000 bps above the next open and every sell 5.000 bps below it (configured 5.0 bps); range buys 5.000 to 5.000, sells 5.000 to 5.000

### 9. Repeated runs, duplicate records, restatement detection: PASS

two runs on the same data give identical output (fingerprint b9a8df33dbd2e430 vs b9a8df33dbd2e430); duplicate trade records 0; overlapping holdings of one stock 0; restatement check: 0 changes for identical history, 1 detected when one earlier trade is dropped; a doctored ledger with a duplicate trade is refused: True

## Actual simulated trades (first 15 of the window)

| symbol     | entry_date          |   shares |   entry_price | exit_date           |   exit_price |   costs |   net_pnl | reason   |
|:-----------|:--------------------|---------:|--------------:|:--------------------|-------------:|--------:|----------:|:---------|
| LEMONTREE  | 2026-01-05 00:00:00 |      648 |      154.067  | 2026-01-06 00:00:00 |     150.924  | 235.109 | -2271.45  | signal   |
| NETWEB     | 2026-01-05 00:00:00 |       32 |     3043.62   | 2026-01-06 00:00:00 |    3285.31   | 239.812 |  7494.04  | signal   |
| CCL        | 2026-01-05 00:00:00 |      110 |      907.52   | 2026-01-06 00:00:00 |     927.438  | 239.471 |  1951.51  | signal   |
| SWIGGY     | 2026-01-05 00:00:00 |      257 |      387.394  | 2026-01-06 00:00:00 |     378.211  | 234.162 | -2594.15  | signal   |
| NATCOPHARM | 2026-01-05 00:00:00 |       96 |      889.937  | 2026-01-06 00:00:00 |     904.962  | 206.708 |  1235.66  | signal   |
| WELSPUNLIV | 2026-01-06 00:00:00 |      626 |      131.987  | 2026-01-07 00:00:00 |     129.318  | 197.236 | -1868.11  | signal   |
| BSOFT      | 2026-01-06 00:00:00 |      243 |      418.017  | 2026-01-08 00:00:00 |     433.21   | 244.918 |  3447.08  | signal   |
| LTTS       | 2026-01-05 00:00:00 |       23 |     4337.45   | 2026-01-09 00:00:00 |    4328.29   | 236.836 |  -447.385 | signal   |
| CEMPRO     | 2026-01-05 00:00:00 |      129 |      769.217  | 2026-01-09 00:00:00 |     716.457  | 228.819 | -7034.82  | signal   |
| GRAVITA    | 2026-01-06 00:00:00 |       56 |     1809.05   | 2026-01-09 00:00:00 |    1706.94   | 234.564 | -5952.79  | signal   |
| APARINDS   | 2026-01-05 00:00:00 |       12 |     8243.51   | 2026-01-13 00:00:00 |    7845.82   | 230.245 | -5002.54  | signal   |
| CUPID      | 2026-01-05 00:00:00 |     1463 |       68.2341 | 2026-01-13 00:00:00 |      86.1969 | 264.431 | 26015.1   | signal   |
| ABDL       | 2026-01-07 00:00:00 |      147 |      546.543  | 2026-01-13 00:00:00 |     486.69   | 184.779 | -8983.15  | signal   |
| NBCC       | 2026-01-08 00:00:00 |      882 |      114.757  | 2026-01-13 00:00:00 |     106.795  | 233.01  | -7255.29  | signal   |
| M&MFIN     | 2026-01-06 00:00:00 |      269 |      377.793  | 2026-01-14 00:00:00 |     354.64   | 234.746 | -6463.05  | signal   |

## Orders generated for the next session

| side   | symbol     | reason   |     score |   est_price |   est_shares |
|:-------|:-----------|:---------|----------:|------------:|-------------:|
| SELL   | DEEPAKFERT | signal   | nan       |     1420.7  |           59 |
| SELL   | UNITDSPR   | signal   | nan       |     1435    |           55 |
| SELL   | LICHSGFIN  | signal   | nan       |      569.9  |          153 |
| SELL   | ABBOTINDIA | signal   | nan       |    27120    |            3 |
| BUY    | PRESTIGE   | signal   |  -3.54453 |     1659.7  |            3 |
| BUY    | SAGILITY   | signal   |  -3.67539 |       43.05 |          115 |
| BUY    | GLAXO      | signal   |  -3.77509 |     2799.5  |            1 |
| BUY    | EMBASSY    | signal   |  -4.04851 |      421.79 |           11 |

## Open positions

| symbol     | entry_date          |   shares |   entry_price |   last_price |   unrealised_pnl |
|:-----------|:--------------------|---------:|--------------:|-------------:|-----------------:|
| DEEPAKFERT | 2026-12-11 00:00:00 |       59 |     1451.23   |      1420.7  |        -1800.99  |
| UNITDSPR   | 2026-12-14 00:00:00 |       55 |     1430.71   |      1435    |          235.675 |
| ADANIPORTS | 2026-12-16 00:00:00 |       46 |     1828.91   |      1825.4  |         -161.643 |
| LICHSGFIN  | 2026-12-17 00:00:00 |      153 |      562.081  |       569.9  |         1196.33  |
| IDFCFIRSTB | 2026-12-17 00:00:00 |     1071 |       80.3902 |        81.47 |         1156.5   |
| WIPRO      | 2026-12-17 00:00:00 |      462 |      185.993  |       186.8  |          372.861 |
| ABBOTINDIA | 2026-12-18 00:00:00 |        3 |    26808.4    |     27120    |          934.808 |
| HINDUNILVR | 2026-12-18 00:00:00 |       40 |     2168.08   |      2177.6  |          380.664 |
| MAHABANK   | 2026-12-18 00:00:00 |      921 |       94.4472 |        94    |         -411.873 |
| TCS        | 2026-12-18 00:00:00 |       34 |     2512.26   |      2540    |          943.313 |
