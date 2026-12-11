# Point-in-time membership: nifty200

Log events: 466 from 2011-11-22 to 2020-07-31; 39 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 111 names; official list: 200; in common: 44 (precision 39.6%, recall 22.0%, Jaccard 16.5%).
In the log's final state but not in today's list (60 shown): aarti industries, abbott, adani gas, adani transmission, aditya birla fashion and retail, ajanta pharmaceuticals, alkem laboratories, amara raja batteries, apollo hospitals enterprises, balkrishna industries, bandhan bank, bata, berger paints, bharti infratel, bombay burmah trading corporation, castrol, cesc, city union bank, coromandel international, crompton greaves consumer electricals, dalmia bharat, dr lal path labs, edelweiss financial services, emami, endurance technologies, escorts, future retail, general insurance corporation of, godrej agrovet, godrej industries, gujarat gas, hdfc standard life insurance company, hexaware technologies, housing and urban development corporation, icici prudential life insurance company, idfc bank, indiabulls housing finance, indiabulls ventures, infotech enterprises, ipca laboratories
In today's list but not in the log's final state: 360 one wam, abb, adani energy solutions, adani enterprises, adani green energy, adani ports and special economic zone, adani total gas, ambuja cements, apar industries, apl apollo tubes, apollo hospitals enterprise, ashok leyland, asian paints, astral, aurobindo pharma, axis bank, bajaj auto, bank of, bank of baroda, bank of maharashtra, bharat dynamics, bharat electronics, bharat forge, bharat heavy electricals, bharat petroleum corporation, bharti airtel, billionbrains garage ventures, biocon, blue star, bosch, bse, canara bank, cg power and industrial solutions, cipla, coal, cochin shipyard, coforge, colgate palmolive, cummins, dabur

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- Snapshot 2013-04-15: replay 36 names vs snapshot 200; in common 36; precision 100.0%, recall 18.0%, Jaccard 18.0%

Snapshot files: 2013-04: used indices_dataApr2013/cnx200_Apr2013.csv (200 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price'])

## Names that could not be mapped to a trading symbol: 101

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| bharti infratel | 4823 |
| indiabulls housing finance | 4771 |
| infotech enterprises | 4641 |
| berger paints | 4634 |
| sks microfinance | 4466 |
| rajesh exports | 4092 |
| ajanta pharmaceuticals | 4092 |
| natco pharma | 4092 |
| coromandel international | 4081 |
| edelweiss financial services | 3916 |
| procter and gamble hygiene and health care | 3906 |
| jubilant life sciences | 3906 |
| the ramco cements | 3906 |
| syngene international | 3906 |
| national buildings construction corporation | 3906 |
| alkem laboratories | 3724 |
| aditya birla fashion and retail | 3724 |
| idfc bank | 3724 |
| crompton greaves consumer electricals | 3678 |
| rbl bank | 3609 |
| balkrishna industries | 3546 |
| mangalore refinery and petrochemicals | 3545 |
| icici prudential life insurance company | 3542 |
| manappuram finance | 3542 |
| endurance technologies | 3542 |
| mahanagar gas | 3486 |
| pnb housing finance | 3486 |
| housing and urban development corporation | 3329 |
| quess corp | 3269 |
| v guard industries | 3231 |
| pfizer | 3178 |
| indiabulls ventures | 3175 |
| general insurance corporation of | 3175 |
| godrej agrovet | 3175 |
| future retail | 3118 |
| dalmia bharat | 2999 |
| l and t technology services | 2996 |
| escorts | 2996 |
| larsen and toubro infotech | 2996 |
| bandhan bank | 2996 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).