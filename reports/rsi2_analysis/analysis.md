# RSI(2) diagnostic analysis, 2026-12-20 (registered settings untouched; NOT forward-test evidence)

Settings: {'entry_thr': 10.0, 'exit_thr': 65.0, 'ma': 200, 'rsi_n': 2, 'regime': True}. Universe: 499 of 500 current Nifty 500 stocks had prices (official list (https://niftyindices.com/IndexConstituent/ind_nifty500list.csv)); sector labels for 500 stocks. Costs are Zerodha delivery rates; slippage 5 bps each side; position cap 10% and 10 positions.

## The 2026 replay (2026-01-02 to 2026-12-18)

Account 1,000,000 -> 869,302 (-13.07%) from 2026-01-02 to 2026-12-18; 178 closed trades, 10 still open.

### 1. Gross versus net

| Step                                                             |     Rupees |
|:-----------------------------------------------------------------|-----------:|
| Profit/loss on closed trades, open-to-open, before ANY friction  |  -76,213.0 |
| minus slippage (5 bps on each buy and each sell)                 |  -16,428.2 |
| = GROSS profit/loss (what the signals earned at realistic fills) |  -92,641.2 |
| minus charges on closed trades (all components below)            |  -39,248.4 |
| = NET profit/loss on closed trades                               | -131,889.6 |
| plus open positions: unrealised profit/loss                      |    2,197.9 |
| minus buy-side charges already paid on open positions            |   -1,006.7 |
| = change in account value                                        | -130,698.5 |

Share of the net loss on closed trades that is friction (slippage + charges): 42%; share that is the signals themselves losing money before any friction: 58%.

### 2. Cost breakdown

|                                                      |     Rupees |   % of buy+sell value |
|:-----------------------------------------------------|-----------:|----------------------:|
| STT                                                  | 32,856.448 |                 0.100 |
| Exchange (NSE)                                       |    975.836 |                 0.003 |
| SEBI fee                                             |     32.856 |                 0.000 |
| GST on exchange + SEBI                               |    181.565 |                 0.001 |
| Stamp duty                                           |  2,471.182 |                 0.008 |
| DP charge (incl. GST)                                |  2,730.520 |                 0.008 |
| Brokerage                                            |      0.000 |                 0.000 |
| Slippage (not a charge; paid through the fill price) | 16,428.205 |                 0.050 |
| TOTAL charges (excluding slippage)                   | 39,248.407 |                 0.119 |
| TOTAL friction (charges + slippage)                  | 55,676.612 |                 0.169 |
| Check: charges recorded by the engine                | 39,248.407 |               nan     |

Traded value 32,856,448 (32.9x starting capital). Average round trip: charges 220 (0.238% of the buy value) plus slippage 92 (0.100%).

### 3. Counterfactual: same signals with frictions removed (diagnostic only)

| Diagnostic run (same signals)          |   Final account | Return   |   Closed trades |
|:---------------------------------------|----------------:|:---------|----------------:|
| actual (registered settings)           |       869,301.5 | -13.07%  |             178 |
| no charges, with slippage              |       906,542.8 | -9.35%   |             178 |
| charges, no slippage                   |       884,387.6 | -11.56%  |             178 |
| no charges, no slippage (frictionless) |       923,648.6 | -7.64%   |             178 |

### 4. Trade statistics

|                                        |   trades | win rate   |   average win |   average loss |   payoff (avg win / avg loss) |   profit factor |   expectancy per trade |    total |
|:---------------------------------------|---------:|:-----------|--------------:|---------------:|------------------------------:|----------------:|-----------------------:|---------:|
| net (after all costs)                  |      178 | 51.7%      |         2,606 |         -4,321 |                           0.6 |             0.7 |                   -741 | -131,890 |
| gross (after slippage, before charges) |      178 | 54.5%      |         2,686 |         -4,360 |                           0.6 |             0.7 |                   -520 |  -92,641 |
| open-to-open (no friction)             |      178 | 55.1%      |         2,751 |         -4,323 |                           0.6 |             0.8 |                   -428 |  -76,213 |

Average return per trade: open-to-open -0.434%, net -0.771%; median net 0.199%; worst single trade -23.4% (APLAPOLLO), best 26.1% (CUPID).

### 5. Account drawdown

|    | max drawdown   | peak date   |   peak value | trough date   |   trough value | recovered     |   peak-to-trough days |
|:---|:---------------|:------------|-------------:|:--------------|---------------:|:--------------|----------------------:|
|    | -15.8%         | 2026-01-07  |    1,016,784 | 2026-12-16    |        856,218 | not recovered |                   343 |

### 6. Holding period

Average 3.4 trading sessions (5.1 calendar days); median 3; longest 14.

| hold_sessions   |   trades |   win_rate |   avg_raw_ret_pct |   avg_net_ret_pct |   raw_pnl |   net_pnl |
|:----------------|---------:|-----------:|------------------:|------------------:|----------:|----------:|
| 1 session       |     35.0 |       51.4 |               0.0 |              -0.3 |    -111.2 | -11,018.5 |
| 2               |     38.0 |       71.0 |               1.4 |               1.1 |  48,608.0 |  36,788.3 |
| 3               |     30.0 |       53.3 |              -0.6 |              -0.9 | -17,534.1 | -27,062.2 |
| 4-5             |     46.0 |       50.0 |              -0.6 |              -1.0 | -29,199.0 | -43,523.4 |
| 6-10            |     26.0 |       30.8 |              -2.5 |              -2.8 | -58,626.3 | -66,795.5 |
| 11+             |      3.0 |        0.0 |              -6.9 |              -7.2 | -19,350.4 | -20,278.3 |

### 7. Why trades ended

| exit_cause                                    |   trades |   win_rate |   avg_raw_ret_pct |    raw_pnl |    net_pnl |
|:----------------------------------------------|---------:|-----------:|------------------:|-----------:|-----------:|
| RSI(2) rose above 65 (the intended exit)      |    110.0 |       76.4 |               1.9 |  195,527.9 |  161,002.3 |
| closed below its 200-day average (trend lost) |     46.0 |        2.2 |              -5.3 | -228,276.3 | -242,427.4 |
| index fell below its 200-day average          |     22.0 |       31.8 |              -1.9 |  -43,464.6 |  -50,464.5 |

Average overnight gap into the entry fill (open versus the signal day's close): -0.00%; average gap at the exit fill: -0.02%. Average RSI(2) on the signal day: 7.8.

### 8. Stocks

73 of 147 stocks lost money. The 5 worst stocks account for 26% of all losses on losing stocks; the 5 best made 57,525.

Worst 10:

| symbol     | sector                         |   trades |   raw_pnl |   net_pnl |
|:-----------|:-------------------------------|---------:|----------:|----------:|
| STLTECH    | Telecommunication              |        2 | -21,110.0 | -21,686.0 |
| APLAPOLLO  | Capital Goods                  |        1 | -20,792.0 | -21,065.0 |
| JKTYRE     | Automobile and Auto Components |        1 | -17,847.0 | -18,157.0 |
| CEATLTD    | Automobile and Auto Components |        1 | -17,069.0 | -17,373.0 |
| MINDACORP  | Automobile and Auto Components |        2 | -12,126.0 | -12,764.0 |
| LTM        | Information Technology         |        1 | -10,773.0 | -11,076.0 |
| ADANIENSOL | Power                          |        2 |  -9,825.0 | -10,439.0 |
| ABDL       | Fast Moving Consumer Goods     |        2 |  -9,344.0 |  -9,948.0 |
| BALKRISIND | Automobile and Auto Components |        1 |  -9,576.0 |  -9,887.0 |
| UNOMINDA   | Automobile and Auto Components |        2 |  -8,361.0 |  -9,016.0 |

Best 10:

| symbol     | sector                         |   trades |   raw_pnl |   net_pnl |
|:-----------|:-------------------------------|---------:|----------:|----------:|
| CUPID      | Fast Moving Consumer Goods     |        2 |  32,295.0 |  31,581.0 |
| NETWEB     | Information Technology         |        1 |   7,835.0 |   7,494.0 |
| M&M        | Automobile and Auto Components |        1 |   7,177.0 |   6,849.0 |
| SAGILITY   | Information Technology         |        3 |   7,017.0 |   6,064.0 |
| ABCAPITAL  | Financial Services             |        1 |   5,863.0 |   5,537.0 |
| HINDALCO   | Metals & Mining                |        1 |   5,802.0 |   5,468.0 |
| WELCORP    | Capital Goods                  |        2 |   5,985.0 |   5,384.0 |
| GMRAIRPORT | Services                       |        2 |   5,713.0 |   5,050.0 |
| MAXHEALTH  | Healthcare                     |        1 |   5,221.0 |   4,919.0 |
| TECHM      | Information Technology         |        3 |   5,779.0 |   4,805.0 |

### 9. Sectors (today's NSE classification)

Sector known for 100% of trades.

| sector                         |   trades |   stocks |   win_rate |   raw_pnl |   net_pnl |
|:-------------------------------|---------:|---------:|-----------:|----------:|----------:|
| Automobile and Auto Components |     22.0 |     18.0 |       36.4 | -47,957.9 | -54,781.3 |
| Telecommunication              |     10.0 |      6.0 |       40.0 | -31,060.4 | -34,121.8 |
| Capital Goods                  |     19.0 |     15.0 |       47.4 | -27,472.1 | -33,339.4 |
| Construction                   |      5.0 |      4.0 |        0.0 | -16,461.9 | -18,028.8 |
| Consumer Services              |      5.0 |      5.0 |        0.0 |  -9,123.1 | -10,689.2 |
| Power                          |      7.0 |      5.0 |       42.9 |  -7,168.7 |  -9,312.3 |
| Financial Services             |     34.0 |     30.0 |       58.8 |   2,192.0 |  -8,603.3 |
| Oil Gas & Consumable Fuels     |      9.0 |      7.0 |       55.6 |  -4,716.2 |  -7,414.8 |
| Metals & Mining                |      9.0 |      9.0 |       44.4 |  -2,306.7 |  -5,253.1 |
| Construction Materials         |      3.0 |      3.0 |       66.7 |  -2,531.2 |  -3,455.7 |
| Chemicals                      |      5.0 |      5.0 |       40.0 |     351.4 |  -1,224.7 |
| Consumer Durables              |      5.0 |      5.0 |       60.0 |   1,061.1 |    -493.8 |
| Realty                         |      4.0 |      3.0 |       50.0 |   1,973.5 |     732.6 |
| Services                       |      7.0 |      5.0 |       71.4 |   8,723.8 |   6,471.1 |
| Information Technology         |     18.0 |     13.0 |       66.7 |  12,416.1 |   6,791.5 |
| Healthcare                     |      9.0 |      9.0 |       88.9 |  17,508.5 |  14,767.9 |
| Fast Moving Consumer Goods     |      7.0 |      5.0 |       71.4 |  28,358.8 |  26,065.5 |

### 10. Market conditions at entry (index = Nifty 50 price, the strategy's own market filter series)

Rising/sideways/falling is the index's return over the previous 63 sessions (thresholds +5% / -5%, fixed before looking).

| market                             |   trades |   win_rate |   avg_raw_ret_pct |   avg_net_ret_pct |   raw_pnl |   net_pnl |
|:-----------------------------------|---------:|-----------:|------------------:|------------------:|----------:|----------:|
| rising (63-day index return > +5%) |     61.0 |       50.8 |              -0.3 |              -0.6 | -16,557.6 | -35,017.2 |
| sideways (-5% to +5%)              |    117.0 |       52.1 |              -0.5 |              -0.8 | -59,655.4 | -96,872.4 |

Trading days in the window: 237; index above its 200-day average (strategy allowed to hold) on 67 days (28%); the strategy is forced flat the rest of the time.

### 11. Month by month

| Date    |   account return % |   index return % (Nifty 50) |   trades entered |   net P&L from trades exited |   days index above 200d |
|:--------|-------------------:|----------------------------:|-----------------:|-----------------------------:|------------------------:|
| 2026-01 |               -5.3 |                       nan   |             58.0 |                    -49,322.2 |                    19.0 |
| 2026-02 |                2.4 |                        -0.6 |             51.0 |                     54,799.6 |                    18.0 |
| 2026-03 |               -4.3 |                       -11.3 |              0.0 |                    -77,653.4 |                     0.0 |
| 2026-04 |                0.0 |                         7.5 |              0.0 |                          0.0 |                     0.0 |
| 2026-05 |                0.0 |                        -1.9 |              0.0 |                          0.0 |                     0.0 |
| 2026-06 |                0.0 |                         1.4 |              0.0 |                          0.0 |                     0.0 |
| 2026-07 |                0.0 |                         2.2 |              0.0 |                          0.0 |                     0.0 |
| 2026-08 |                0.0 |                        -1.2 |              0.0 |                          0.0 |                     0.0 |
| 2026-09 |                0.0 |                        -6.1 |              0.0 |                          0.0 |                     0.0 |
| 2026-10 |                0.0 |                         1.9 |              0.0 |                          0.0 |                     0.0 |
| 2026-11 |               -5.0 |                        13.4 |             36.0 |                    -32,242.2 |                    16.0 |
| 2026-12 |               -1.4 |                        -1.6 |             33.0 |                    -27,471.4 |                    14.0 |


## Same strategy, year by year since 2018-01-01 (today's index members only, so flattering: stocks that fell out of the index are missing)

Total: 4050 trades; open-to-open profit 3,479,499, gross 2,805,133, charges 1,560,661, net 1,244,472; account 1,000,000 -> 2,247,497.

|   year |   trades |   win_rate |     raw_pnl |   gross_pnl |   charges |     net_pnl |   avg_raw_ret_pct |   account return % |   index return % (Nifty 50) |   days index above 200d |
|-------:|---------:|-----------:|------------:|------------:|----------:|------------:|------------------:|-------------------:|----------------------------:|------------------------:|
|   2018 |    467.0 |       53.5 |   -44,345.2 |   -87,259.2 | 102,544.7 |  -189,803.9 |              -0.1 |              -19.2 |                         3.1 |                   194.0 |
|   2019 |    474.0 |       57.0 |    43,618.9 |     8,966.2 |  84,284.4 |   -75,318.2 |               0.1 |               -9.5 |                        12.0 |                   184.0 |
|   2020 |    390.0 |       65.1 |   333,135.7 |   301,390.5 |  76,512.0 |   224,878.5 |               1.1 |               29.4 |                        14.9 |                   156.0 |
|   2021 |    641.0 |       67.7 | 1,437,026.7 | 1,336,024.8 | 234,203.9 | 1,101,821.0 |               1.4 |              117.2 |                        24.1 |                   248.0 |
|   2022 |    411.0 |       54.5 |  -181,109.2 |  -250,938.2 | 161,515.2 |  -412,453.3 |              -0.3 |              -20.7 |                         4.3 |                   160.0 |
|   2023 |    528.0 |       64.0 | 1,044,902.7 |   942,303.5 | 236,050.0 |   706,253.4 |               1.0 |               43.3 |                        20.0 |                   227.0 |
|   2024 |    541.0 |       60.4 |   911,943.5 |   768,404.7 | 327,248.8 |   441,156.0 |               0.6 |               19.7 |                         8.8 |                   235.0 |
|   2025 |    406.0 |       54.9 |   109,509.6 |     7,447.3 | 233,056.0 |  -225,608.7 |               0.1 |               -8.1 |                        10.5 |                   176.0 |
|   2026 |    192.0 |       54.2 |  -175,183.5 |  -221,206.4 | 105,245.9 |  -326,452.3 |              -0.4 |              -12.6 |                        -1.5 |                    68.0 |

