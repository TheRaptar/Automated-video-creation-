# Point-in-time membership: nifty200

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-07-31 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 200 members; the replayed index had 208 names at the end (min 153, max 200 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Log events: 466 from 2011-11-22 to 2020-07-31; 34 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 208 names; official list: 200; in common: 115 (precision 55.3%, recall 57.5%, Jaccard 39.2%).
In the log's final state but not in today's list (60 shown): aarti industries, abbott, acc, adani gas, adani transmission, aditya birla fashion and retail, ajanta pharmaceuticals, alkem laboratories, amara raja batteries, apollo hospitals enterprises, apollo tyres, balkrishna industries, bandhan bank, bata, berger paints, bharti infratel, bombay burmah trading corporation, cadila healthcare, castrol, cesc, city union bank, coromandel international, crompton greaves consumer electricals, dalmia bharat, dr lal path labs, edelweiss financial services, emami, endurance technologies, escorts, future retail, general insurance corporation of, gmr infrastructure, godrej agrovet, godrej industries, gujarat gas, gujarat state petronet, havell s, hdfc standard life insurance company, hexaware technologies, housing and urban development corporation
In today's list but not in the log's final state: 360 one wam, abb, adani energy solutions, adani enterprises, adani green energy, adani total gas, apar industries, apl apollo tubes, apollo hospitals enterprise, astral, bank of maharashtra, bharat dynamics, billionbrains garage ventures, blue star, bse, cg power and industrial solutions, cochin shipyard, coforge, dixon technologies, eternal, fsn e commerce ventures, ge vernova t and d, gmr airports, godfrey phillips, havells, hdfc life insurance company, hindustan aeronautics, hindustan copper, hitachi energy, hyundai motor, icici prudential asset management company, idfc first bank, indian bank, indian railway finance corporation, indian renewable energy development agency, indus towers, itc, jindal steel, jio financial services, kalyan jewellers

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- Snapshot 2013-04-15: replay 200 names vs snapshot 200; in common 200; precision 100.0%, recall 100.0%, Jaccard 100.0%

Snapshot files: 2013-04: used indices_dataApr2013/cnx200_Apr2013.csv (200 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 100

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| bharti infratel | 4824 |
| indiabulls housing finance | 4772 |
| infotech enterprises | 4642 |
| berger paints | 4635 |
| sks microfinance | 4467 |
| ajanta pharmaceuticals | 4093 |
| natco pharma | 4093 |
| rajesh exports | 4093 |
| coromandel international | 4082 |
| edelweiss financial services | 3917 |
| the ramco cements | 3907 |
| procter and gamble hygiene and health care | 3907 |
| jubilant life sciences | 3907 |
| national buildings construction corporation | 3907 |
| syngene international | 3907 |
| aditya birla fashion and retail | 3725 |
| alkem laboratories | 3725 |
| idfc bank | 3725 |
| crompton greaves consumer electricals | 3679 |
| rbl bank | 3610 |
| balkrishna industries | 3547 |
| manappuram finance | 3543 |
| icici prudential life insurance company | 3543 |
| endurance technologies | 3543 |
| mahanagar gas | 3487 |
| pnb housing finance | 3487 |
| mangalore refinery and petrochemicals | 3361 |
| housing and urban development corporation | 3330 |
| quess corp | 3270 |
| v guard industries | 3232 |
| pfizer | 3179 |
| general insurance corporation of | 3176 |
| indiabulls ventures | 3176 |
| godrej agrovet | 3176 |
| future retail | 3119 |
| dalmia bharat | 3000 |
| l and t technology services | 2997 |
| bandhan bank | 2997 |
| escorts | 2997 |
| larsen and toubro infotech | 2997 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).