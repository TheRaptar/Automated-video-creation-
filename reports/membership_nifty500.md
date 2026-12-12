# Point-in-time membership: nifty500

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-09-14 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 500 members; the replayed index had 518 names at the end (min 393, max 499 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Log events: 2495 from 1998-08-01 to 2020-09-14; 59 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 518 names; official list: 500; in common: 271 (precision 52.3%, recall 54.2%, Jaccard 36.3%).
In the log's final state but not in today's list (60 shown): 3m, aanjaneya lifecare, adani gas, adani transmission, aditya birla fashion and retail, advanced enzyme tech, affle, akzo nobel, alembic pharmaceuticals, alkyl amines chemicals, allcargo logistics, alstom, alstom t and d, amara raja batteries, amtek, apollo hospitals enterprises, arvind fashions, ashoka buildcon, aster dm healthcare, astral poly technik, astrazenca pharma, bajaj corp, bajaj electricals, bajaj hindusthan, balmer lawrie and co, basf, bayer cropscience, bharat rasayan, bharti infratel, birla corporation, bliss gvs pharma, blue dart express, bombay burmah trading corporation, bombay dyeing and manufacturing co, cadila healthcare, care, century plyboards, century textile and industries, cera sanitaryware, crompton greaves
In today's list but not in the log's final state: 360 one wam, aadhar housing finance, acme solar holdings, action construction equipment, acutaas chemicals, adani energy solutions, adani enterprises, adani total gas, aditya birla real estate, aditya birla sun life amc, aditya infotech, aegis vopak terminals, aether industries, afcons infrastructure, affle 3i, allied blenders and distillers, amara raja energy and mobility, anand rathi wealth, anant raj, angel one, anthem biosciences, anupam rasayan, apar industries, apollo hospitals enterprise, aptus value housing finance, asahi glass, aster dm quality care, astral, ather energy, authum investment and infrastructure, awl agri business, azad engineering, bagmane prime office reit, bajaj housing finance, belrise industries, bharat coking coal, bharti hexacom, billionbrains garage ventures, black box, bls international services

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- Snapshot 2013-04-15: replay 499 names vs snapshot 499; in common 499; precision 100.0%, recall 100.0%, Jaccard 100.0%

Snapshot files: 2013-04: used indices_dataApr2013/cnx500_Apr2013.csv (500 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 211

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| d b corp | 4932 |
| bharti infratel | 4932 |
| mahindra holidays and resorts | 4824 |
| kolte patil developers | 4824 |
| kaveri seed company | 4824 |
| jk lakshmi cement | 4824 |
| jyothy laboratories | 4670 |
| indiabulls housing finance | 4642 |
| justdial | 4642 |
| bajaj corp | 4642 |
| inox leisure | 4642 |
| care | 4642 |
| national buildings construction corporation | 4642 |
| rain industries | 4548 |
| ashoka buildcon | 4467 |
| repco home finance | 4467 |
| astral poly technik | 4467 |
| alembic pharmaceuticals | 4467 |
| tv today network | 4439 |
| vinati organics | 4278 |
| future consumer enterprise | 4278 |
| gulf oil lubricants | 4250 |
| vrl logistics | 4093 |
| krbl | 4093 |
| symphony | 4093 |
| orient cement | 4093 |
| siti cable network | 4093 |
| future retail | 4072 |
| pnc infratech | 4072 |
| styrolution abs | 3907 |
| cera sanitaryware | 3907 |
| heidelbergcement | 3907 |
| mahindra cie automotive | 3907 |
| v guard industries | 3907 |
| gujarat gas | 3907 |
| take solutions | 3907 |
| aditya birla fashion and retail | 3907 |
| hitachi home and life solutions | 3907 |
| adani transmission | 3907 |
| tata motors dvr | 3907 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).