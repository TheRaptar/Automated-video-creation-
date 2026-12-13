# Point-in-time membership: nifty50

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-07-31 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 50 members; the replayed index had 51 names at the end (min 40, max 50 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Log events: 196 from 1996-09-18 to 2020-07-31; 17 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 51 names; official list: 50; in common: 36 (precision 70.6%, recall 72.0%, Jaccard 55.4%).
In the log's final state but not in today's list (15 shown): bharat petroleum corporation, bharti infratel, britannia industries, gail, hero motocorp, housing development finance corporation, i t c, indian oil corporation, indusind bank, sesa goa, shree cement, tata motors, upl, wipro, zee entertainment enterprises
In today's list but not in the log's final state: adani enterprises, apollo hospitals enterprise, bharat electronics, bse, eternal, interglobe aviation, itc, jio financial services, max healthcare institute, sbi life insurance company, shriram finance, tata consumer products, tata motors passenger vehicles, trent

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed.

Snapshot files: 2013-04: used indices_dataApr2013/cnxnifty_Apr2013.csv (50 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 16

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| wipro | 4825 |
| zee entertainment enterprises | 4468 |
| bharti infratel | 3908 |
| indian oil corporation | 3544 |
| upl | 3362 |
| britannia industries | 2816 |
| shree cement | 2460 |
| yes bank | 1819 |
| vedanta | 1162 |
| bosch | 1039 |
| indiabulls housing finance | 910 |
| idea cellular | 735 |
| aurobindo pharma | 731 |
| tata motors dvr | 546 |
| hindustan petroleum corporation | 546 |
| united spirits | 175 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).