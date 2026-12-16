# Point-in-time membership: nifty50

**Anchored replay:** started from the official snapshot of 2013-04-15 (with symbols) and applied only later log events. Membership is valid from 2013-04-15 to 2020-07-31 (the log ends there); later dates are UNKNOWN and excluded from research.
Size check: expected 50 members; the replayed index had 51 names at the end (min 45, max 52 symbols resolved per period). A large drift means exclusions under renamed companies were missed.

Names mapped using NSE's listed-company and change files (exact name match only): 13 (see official_matches.csv); 5976 usable names in those files; 1092 symbol changes read.

**Backward rebuild to 2006-01-01.** Index size by period: min 45, max 52 symbols (expected 50); replaying the whole log from its start would match the April 2013 snapshot with precision 70% and recall 60%; on 2007-01-01 the backward and from-the-start versions share 24 of 51/36 names (Jaccard 38%).

**Members at sample dates** (* = no trading symbol found):

- 2006-06-01 (51 names): abb, acc, ambuja cements, bajaj auto, bharat heavy electricals, bharat petroleum corporation, bharti airtel, cipla, dabur, dr reddy s laboratories, gail, glaxosmithkline pharmaceuticals, grasim industries, hcl technologies, hdfc bank, hero motocorp, hindalco industries, hindustan petroleum corporation, hindustan unilever, housing development finance corporation, i t c, icici bank, idfc, indian petrochemicals corporation*, infosys, jet airways*, larsen and toubro, mahanagar telephone nigam, mahindra and mahindra, maruti suzuki, national aluminium co*, oil and natural gas corporation, oriental bank of commerce*, punjab national bank, ranbaxy laboratories, reliance industries, reliance infrastructure, satyam computer services*, shipping corporation of, state bank of, steel authority of, sun pharmaceutical industries, tata chemicals, tata communications, tata consultancy services, tata motors, tata power co, tata steel, tata tea*, wipro, zee entertainment enterprises
- 2008-06-01 (51 names): abb, acc, ambuja cements, bharat heavy electricals, bharat petroleum corporation, bharti airtel, cairn, cipla, dlf, dr reddy s laboratories, gail, grasim industries, hcl technologies, hdfc bank, hero motocorp, hindalco industries, hindustan unilever, housing development finance corporation, i t c, icici bank, idea cellular, idfc, infosys, larsen and toubro, mahindra and mahindra, maruti suzuki, national aluminium co*, ntpc, oil and natural gas corporation, power grid corporation of, punjab national bank, ranbaxy laboratories, reliance communications, reliance industries, reliance infrastructure, reliance petroleum*, satyam computer services*, siemens, state bank of, steel authority of, sterlite industries*, sun pharmaceutical industries, suzlon energy, tata communications, tata consultancy services, tata motors, tata power co, tata steel, unitech, wipro, zee entertainment enterprises
- 2010-06-01 (50 names): abb, acc, ambuja cements, axis bank, bharat heavy electricals, bharat petroleum corporation, bharti airtel, cairn, cipla, dlf, gail, hcl technologies, hdfc bank, hero motocorp, hindalco industries, hindustan unilever, housing development finance corporation, i t c, icici bank, idea cellular, idfc, infosys, jaiprakash associates, jindal steel and power, kotak mahindra bank, larsen and toubro, mahindra and mahindra, maruti suzuki, ntpc, oil and natural gas corporation, power grid corporation of, punjab national bank, ranbaxy laboratories, reliance capital*, reliance communications, reliance industries, reliance infrastructure, reliance power, siemens, state bank of, steel authority of, sterlite industries*, sun pharmaceutical industries, suzlon energy, tata consultancy services, tata motors, tata power co, tata steel, unitech, wipro
- 2012-06-01 (50 names): acc, ambuja cements, asian paints, axis bank, bajaj auto, bank of baroda, bharat heavy electricals, bharat petroleum corporation, bharti airtel, cairn, cipla, coal, dlf, dr reddy s laboratories, gail, grasim industries, hcl technologies, hdfc bank, hero motocorp, hindalco industries, hindustan unilever, housing development finance corporation, i t c, icici bank, idfc, infosys, jaiprakash associates, jindal steel and power, kotak mahindra bank, larsen and toubro, mahindra and mahindra, maruti suzuki, ntpc, oil and natural gas corporation, power grid corporation of, punjab national bank, ranbaxy laboratories, reliance industries, reliance infrastructure, sesa goa, siemens, state bank of, steel authority of, sterlite industries*, sun pharmaceutical industries, tata consultancy services, tata motors, tata power co, tata steel, wipro

Log events: 196 from 1996-09-18 to 2020-07-31; 37 membership periods.

## Check 1: does replaying the log reproduce TODAY's official list?
Replayed present: 51 names; official list: 50; in common: 36 (precision 70.6%, recall 72.0%, Jaccard 55.4%).
In the log's final state but not in today's list (15 shown): bharat petroleum corporation, bharti infratel, britannia industries, gail, hero motocorp, housing development finance corporation, i t c, indian oil corporation, indusind bank, sesa goa, shree cement, tata motors, upl, wipro, zee entertainment enterprises
In today's list but not in the log's final state: adani enterprises, apollo hospitals enterprise, bharat electronics, bse, eternal, interglobe aviation, itc, jio financial services, max healthcare institute, sbi life insurance company, shriram finance, tata consumer products, tata motors passenger vehicles, trent

Differences are mostly RENAMED companies (the log uses the name at the time). `alias_candidates.csv` suggests pairs; confirm each by hand, then list them in data/name_aliases.csv and re-run.

## Check 2: does the replay match an official snapshot?

- NOT VERIFIED: the only snapshot is the one the replay started from. Accuracy after that date is unmeasured; a second, later official snapshot is needed.

Snapshot files: 2013-04: used indices_dataApr2013/cnxnifty_Apr2013.csv (50 rows; columns ['Date', 'Index Name', 'Symbol', 'Security Name', 'Industry', 'Close Price']); EQUITY_L.csv: downloaded; symbolchange.csv: downloaded; namechange.csv: downloaded

## Names that could not be mapped to a trading symbol: 5

These are members (since 2009) that we cannot price: delisted, merged or renamed companies. Largest by time spent as a member:

| name | member-days since 2009 |
|---|---|
| sterlite industries | 1366 |
| reliance capital | 1001 |
| national aluminium co | 294 |
| reliance petroleum | 167 |
| satyam computer services | 11 |

Status: UNCONFIRMED (reconstructed from an official log; accuracy measured by the two checks above, not guaranteed).