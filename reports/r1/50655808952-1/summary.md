# Pre-2006 NSE feasibility audit — R1

Data audit only; no strategy was tested. January weekdays 1996–2005 plus official split/bonus event windows. Cohort frozen from first available January 1996 EQ session.

- Seed: 1996-01-01, 20 symbols selected without conditioning on survival.
- Sampled weekdays: 222; read 212; explicit fetch errors 0; remaining days absent (holidays or gaps, not assumed holidays).
- Symbol-change source: official records (symbol identity still unverified where reused); ambiguous price rows excluded: 0.
- Corporate-action records: 2408; failed years: none; unreadable split/bonus mentions across source: 1.
- Invalid OHLC rows: 1; selected official parsed events: 0.
- Stocks with >=20 independent return pairs: 11/20; return agreement within 2 percentage points: 1612/1612.
- Comparable split events: NSE 0, independent 6, one-to-one matches 0.

| symbol     |   nse_rows |   independent_rows |   overlap |   return_pairs |   within_2pp |   comparable_nse_splits |   independent_splits |   matched_splits | status                                                         |
|:-----------|-----------:|-------------------:|----------:|---------------:|-------------:|------------------------:|---------------------:|-----------------:|:---------------------------------------------------------------|
| SBIN       |        212 |               2598 |       212 |            202 |          202 |                       0 |                    0 |                0 | independent prices returned; identity not independently proven |
| RELIANCE   |        212 |               2597 |       212 |            202 |          202 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| TISCO      |        212 |               2600 |       212 |            202 |          202 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| ACC        |        212 |                902 |        63 |             60 |           60 |                       0 |                    0 |                0 | independent prices returned; identity not independently proven |
| THERMAX    |        212 |                905 |        63 |             60 |           60 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| VSNL       |        178 |                902 |        63 |             60 |           60 |                       0 |                    0 |                0 | independent prices returned; identity not independently proven |
| IPCL       |        212 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| LML        |        212 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| L&T        |        193 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| BHEL       |        211 |               2597 |       211 |            201 |          201 |                       0 |                    0 |                0 | independent prices returned; identity not independently proven |
| GRMAGNET   |        123 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| FEDERALBNK |        190 |               2599 |       190 |            181 |          181 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| EIHOTEL    |        212 |               2600 |       212 |            202 |          202 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| MYSORECEM  |        211 |               2597 |       211 |            201 |          201 |                       0 |                    0 |                0 | independent prices returned; identity not independently proven |
| ESTERIND   |         99 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| AHMEDFORGE |        162 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| ZODIACLOTH |        158 |                902 |        43 |             41 |           41 |                       0 |                    1 |                0 | independent prices returned; identity not independently proven |
| HINDIND    |         98 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| TATADVMATL |         97 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |
| BTWIND     |         88 |                  0 |         0 |              0 |            0 |                       0 |                    0 |                0 | no independent prices                                          |

**NOT CLEARED for pre-2006 strategy testing.** This limited audit does not prove full daily coverage, point-in-time membership, delisted identity, dividend/right/demerger adjustments, or independent source identity. Missing/empty Yahoo evidence is not a match. All mismatches require investigation; full build and separate approval needed before any one-shot test.

Evidence snapshot SHA-256: `bcf7491f1fd8889b271eeb2629a992d1425f2395e17be815970739431d824154`
