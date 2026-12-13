# Point-in-time membership: nifty200

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-07-31 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 200 members; the replayed index had 208 names at the end (min 156, max 200 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Log events: 466 from 2011-11-22 to 2020-07-31; 34 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 208 names; official list: 200; in common: 115 (precision 55.3%, recall 57.5%, Jaccard 39.2%).
In the log's final state but not in today's list (60 shown): aarti industries, abbott, acc, adani gas, adani transmission, aditya birla fashion and retail, ajanta pharmaceuticals, alkem laboratories, amara raja batteries, apollo hospitals enterprises, apollo tyres, balkrishna industries, bandhan bank, bata, berger paints, bharti infratel, bombay burmah trading corporation, cadila healthcare, castrol, cesc, city union bank, coromandel international, crompton greaves consumer electricals, dalmia bharat, dr lal path labs, edelweiss financial services, emami, endurance technologies, escorts, future retail, general insurance corporation of, gmr infrastructure, godrej agrovet, godrej industries, gujarat gas, gujarat state petronet, havell s, hdfc standard life insurance company, hexaware technologies, housing and urban development corporation
In today's list but not in the log's final state: 360 one wam, abb, adani energy solutions, adani enterprises, adani green energy, adani total gas, apar industries, apl apollo tubes, apollo hospitals enterprise, astral, bank of maharashtra, bharat dynamics, billionbrains garage ventures, blue star, bse, cg power and industrial solutions, cochin shipyard, coforge, dixon technologies, eternal, fsn e commerce ventures, ge vernova t and d, gmr airports, godfrey phillips, havells, hdfc life insurance company, hindustan aeronautics, hindustan copper, hitachi energy, hyundai motor, icici prudential asset management company, idfc first bank, indian bank, indian railway finance corporation, indian renewable energy development agency, indus towers, itc, jindal steel, jio financial services, kalyan jewellers

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed.

Snapshot files: 2013-04: used indices_dataApr2013/cnx200_Apr2013.csv (200 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 97

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| infotech enterprises | 4643 |
| berger paints | 4636 |
| sks microfinance | 4468 |
| ajanta pharmaceuticals | 4094 |
| rajesh exports | 4094 |
| natco pharma | 4094 |
| coromandel international | 4083 |
| edelweiss financial services | 3918 |
| the ramco cements | 3908 |
| procter and gamble hygiene and health care | 3908 |
| syngene international | 3908 |
| jubilant life sciences | 3908 |
| national buildings construction corporation | 3908 |
| idfc bank | 3726 |
| aditya birla fashion and retail | 3726 |
| alkem laboratories | 3726 |
| crompton greaves consumer electricals | 3680 |
| rbl bank | 3611 |
| balkrishna industries | 3548 |
| manappuram finance | 3544 |
| icici prudential life insurance company | 3544 |
| endurance technologies | 3544 |
| mahanagar gas | 3488 |
| pnb housing finance | 3488 |
| mangalore refinery and petrochemicals | 3362 |
| housing and urban development corporation | 3331 |
| quess corp | 3271 |
| v guard industries | 3233 |
| pfizer | 3180 |
| indiabulls ventures | 3177 |
| general insurance corporation of | 3177 |
| godrej agrovet | 3177 |
| future retail | 3120 |
| dalmia bharat | 3001 |
| l and t technology services | 2998 |
| hdfc standard life insurance company | 2998 |
| bandhan bank | 2998 |
| escorts | 2998 |
| larsen and toubro infotech | 2998 |
| bombay burmah trading corporation | 2907 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).