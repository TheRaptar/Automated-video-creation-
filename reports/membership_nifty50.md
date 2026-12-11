# Point-in-time membership: nifty50

Log events: 196 from 1996-09-18 to 2020-07-31; 58 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 50 names; official list: 50; in common: 27 (precision 54.0%, recall 54.0%, Jaccard 37.0%).
In the log's final state but not in today's list (23 shown): bharat petroleum corporation, bharti infratel, bharti tele ventures, britannia industries, digital equipment, east hotels, gas authority of, glaxo, hero honda motors, indian oil corporation, indusind bank, infosys technologies, infrastructure development finance company, maruti udyog, reckitt and colman, sesa goa, shree cement, smithkline beecham consumer healthcare, upl, videsh sanchar nigam, wipro, zee entertainment enterprises, zee telefilms
In today's list but not in the log's final state: adani enterprises, apollo hospitals enterprise, bharat electronics, bharti airtel, bse, eternal, hdfc bank, hindalco industries, hindustan unilever, infosys, interglobe aviation, itc, jio financial services, maruti suzuki, max healthcare institute, reliance industries, sbi life insurance company, shriram finance, state bank of, tata consumer products, tata motors passenger vehicles, tata steel, trent

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- Snapshot 2013-04-15: replay 43 names vs snapshot 50; in common 30; precision 69.8%, recall 60.0%, Jaccard 47.6%

Snapshot files: 2013-04: used indices_dataApr2013/cnxnifty_Apr2013.csv (50 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 41

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| east hotels | 6553 |
| videsh sanchar nigam | 6553 |
| glaxo | 6553 |
| infosys technologies | 6553 |
| bharti tele ventures | 6553 |
| zee telefilms | 6553 |
| digital equipment | 6553 |
| hero honda motors | 6553 |
| reckitt and colman | 6553 |
| gas authority of | 6553 |
| smithkline beecham consumer healthcare | 6553 |
| maruti udyog | 6553 |
| wipro | 6374 |
| infrastructure development finance company | 6259 |
| zee entertainment enterprises | 4466 |
| bharti infratel | 3906 |
| indian oil corporation | 3542 |
| upl | 3360 |
| britannia industries | 2814 |
| shree cement | 2458 |
| yes bank | 1819 |
| siemens | 1551 |
| idea cellular | 1373 |
| sterlite industries | 1366 |
| steel authority of | 1366 |
| reliance communications | 1212 |
| reliance power | 1212 |
| vedanta | 1162 |
| bosch | 1039 |
| reliance capital | 1001 |
| indiabulls housing finance | 910 |
| suzlon energy | 813 |
| aurobindo pharma | 731 |
| abb | 638 |
| unitech | 638 |
| tata motors dvr | 546 |
| hindustan petroleum corporation | 546 |
| national aluminium co | 294 |
| united spirits | 175 |
| reliance petroleum | 167 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).