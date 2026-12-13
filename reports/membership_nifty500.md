# Point-in-time membership: nifty500

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-09-14 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 500 members; the replayed index had 518 names at the end (min 396, max 499 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Log events: 2495 from 1998-08-01 to 2020-09-14; 59 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 518 names; official list: 500; in common: 271 (precision 52.3%, recall 54.2%, Jaccard 36.3%).
In the log's final state but not in today's list (60 shown): 3m, aanjaneya lifecare, adani gas, adani transmission, aditya birla fashion and retail, advanced enzyme tech, affle, akzo nobel, alembic pharmaceuticals, alkyl amines chemicals, allcargo logistics, alstom, alstom t and d, amara raja batteries, amtek, apollo hospitals enterprises, arvind fashions, ashoka buildcon, aster dm healthcare, astral poly technik, astrazenca pharma, bajaj corp, bajaj electricals, bajaj hindusthan, balmer lawrie and co, basf, bayer cropscience, bharat rasayan, bharti infratel, birla corporation, bliss gvs pharma, blue dart express, bombay burmah trading corporation, bombay dyeing and manufacturing co, cadila healthcare, care, century plyboards, century textile and industries, cera sanitaryware, crompton greaves
In today's list but not in the log's final state: 360 one wam, aadhar housing finance, acme solar holdings, action construction equipment, acutaas chemicals, adani energy solutions, adani enterprises, adani total gas, aditya birla real estate, aditya birla sun life amc, aditya infotech, aegis vopak terminals, aether industries, afcons infrastructure, affle 3i, allied blenders and distillers, amara raja energy and mobility, anand rathi wealth, anant raj, angel one, anthem biosciences, anupam rasayan, apar industries, apollo hospitals enterprise, aptus value housing finance, asahi glass, aster dm quality care, astral, ather energy, authum investment and infrastructure, awl agri business, azad engineering, bagmane prime office reit, bajaj housing finance, belrise industries, bharat coking coal, bharti hexacom, billionbrains garage ventures, black box, bls international services

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed.

Snapshot files: 2013-04: used indices_dataApr2013/cnx500_Apr2013.csv (500 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 208

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| d b corp | 4933 |
| kolte patil developers | 4825 |
| kaveri seed company | 4825 |
| mahindra holidays and resorts | 4825 |
| jk lakshmi cement | 4825 |
| jyothy laboratories | 4671 |
| justdial | 4643 |
| inox leisure | 4643 |
| care | 4643 |
| bajaj corp | 4643 |
| national buildings construction corporation | 4643 |
| rain industries | 4549 |
| astral poly technik | 4468 |
| alembic pharmaceuticals | 4468 |
| ashoka buildcon | 4468 |
| repco home finance | 4468 |
| tv today network | 4440 |
| vinati organics | 4279 |
| future consumer enterprise | 4279 |
| gulf oil lubricants | 4251 |
| vrl logistics | 4094 |
| siti cable network | 4094 |
| krbl | 4094 |
| orient cement | 4094 |
| symphony | 4094 |
| future retail | 4073 |
| pnc infratech | 4073 |
| styrolution abs | 3908 |
| cera sanitaryware | 3908 |
| heidelbergcement | 3908 |
| hitachi home and life solutions | 3908 |
| gujarat gas | 3908 |
| aditya birla fashion and retail | 3908 |
| take solutions | 3908 |
| mahindra cie automotive | 3908 |
| adani transmission | 3908 |
| bliss gvs pharma | 3908 |
| v guard industries | 3908 |
| relaxo footwears | 3863 |
| maharashtra scooters | 3733 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).