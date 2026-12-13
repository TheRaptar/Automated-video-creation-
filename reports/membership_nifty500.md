# Point-in-time membership: nifty500

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-09-14 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 500 members; the replayed index had 518 names at the end (min 490, max 502 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Names mapped using NSE's listed-company and change files (exact name match only): 174 (see official_matches.csv); 5961 usable names in those files; 1091 symbol changes read.

Log events: 2495 from 1998-08-01 to 2020-09-14; 59 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 518 names; official list: 500; in common: 271 (precision 52.3%, recall 54.2%, Jaccard 36.3%).
In the log's final state but not in today's list (60 shown): 3m, aanjaneya lifecare, adani gas, adani transmission, aditya birla fashion and retail, advanced enzyme tech, affle, akzo nobel, alembic pharmaceuticals, alkyl amines chemicals, allcargo logistics, alstom, alstom t and d, amara raja batteries, amtek, apollo hospitals enterprises, arvind fashions, ashoka buildcon, aster dm healthcare, astral poly technik, astrazenca pharma, bajaj corp, bajaj electricals, bajaj hindusthan, balmer lawrie and co, basf, bayer cropscience, bharat rasayan, bharti infratel, birla corporation, bliss gvs pharma, blue dart express, bombay burmah trading corporation, bombay dyeing and manufacturing co, cadila healthcare, care, century plyboards, century textile and industries, cera sanitaryware, crompton greaves
In today's list but not in the log's final state: 360 one wam, aadhar housing finance, acme solar holdings, action construction equipment, acutaas chemicals, adani energy solutions, adani enterprises, adani total gas, aditya birla real estate, aditya birla sun life amc, aditya infotech, aegis vopak terminals, aether industries, afcons infrastructure, affle 3i, allied blenders and distillers, amara raja energy and mobility, anand rathi wealth, anant raj, angel one, anthem biosciences, anupam rasayan, apar industries, apollo hospitals enterprise, aptus value housing finance, asahi glass, aster dm quality care, astral, ather energy, authum investment and infrastructure, awl agri business, azad engineering, bagmane prime office reit, bajaj housing finance, belrise industries, bharat coking coal, bharti hexacom, billionbrains garage ventures, black box, bls international services

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed.

Snapshot files: 2013-04: used indices_dataApr2013/cnx500_Apr2013.csv (500 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price']); EQUITY_L.csv: downloaded; symbolchange.csv: downloaded; namechange.csv: downloaded

## Names that could not be mapped to a trading symbol: 34

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| justdial | 4643 |
| care | 4643 |
| inox leisure | 4643 |
| future retail | 4073 |
| equitas holdings | 3726 |
| advanced enzyme tech | 3611 |
| ujjivan financial services | 3611 |
| icici prudential life insurance company | 3544 |
| indiabulls ventures | 3362 |
| icici securities | 2998 |
| tcns clothing co | 2816 |
| bayer cropscience | 2634 |
| ptc fin serv | 1827 |
| nitin fire protection industries | 1106 |
| ess dee aluminium | 1099 |
| texmaco rail and eng | 1092 |
| manpasand beverages | 1092 |
| 8k miles soft services | 1092 |
| rasoya proteins | 731 |
| tide water oil | 546 |
| jmt auto | 546 |
| state trading corporation of | 546 |
| hindustan media vent | 546 |
| sintex plastics technology | 543 |
| ndtv | 518 |
| sundaram clayton | 438 |
| infinite computer solutions | 429 |
| pennar industries | 371 |
| shilpi cable tech | 227 |
| excel crop care | 199 |
| united bank of | 185 |
| state bank of mysore | 167 |
| star ferro and cement | 115 |
| mahindra ugine steel co | 94 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).