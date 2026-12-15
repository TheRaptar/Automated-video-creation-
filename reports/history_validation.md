# Event check against Yahoo split lists

Sample: the 150 most traded stocks still trading in December 2014. Window 2006-2014, dates within 3 days, factor within 10%.

Yahoo lists 94 splits/bonuses in the window; our events include 87 of them (93%).

Events from price detection: 4; confirmed by Yahoo: 3 (75%).
Events from NSE records: 99; confirmed by Yahoo: 84 (85%).

Price-detected events by factor (confirmed / total):
- 0.25 or lower: 1 / 2
- 0.25 to 0.5: 2 / 2

Yahoo events we do not have (symbol, date, factor), first 40:
- UNITECH 2006-06-23 0.077
- UNITECH 2006-06-30 0.926
- ONGC 2011-02-08 0.5
- TITAN 2011-06-23 0.1
- FEL 2008-11-05 0.909
- SUNTV 2007-07-23 0.5
- JISLJALEQS 2011-11-08 0.952

Our events Yahoo does not list (may be Yahoo gaps or our false positives), first 40:
- UNITECH 2006-06-23 0.2 nse
- FEL 2006-12-12 0.2 nse
- PUNJLLOYD 2007-03-29 0.2 nse
- SUNTV 2007-07-23 0.25 detected
- JPASSOCIAT 2007-12-17 0.2 nse
- ROLTA 2008-01-24 0.5 nse
- JPASSOCIAT 2009-12-17 0.6666666666666666 nse
- LITL 2010-01-04 0.1 nse
- IVRCLINFRA 2010-03-18 0.5 nse
- HDFC 2010-08-18 0.2 nse
- SINTEX 2010-10-27 0.5 nse
- ONGC 2011-02-08 0.25 nse
- DRREDDY 2011-03-17 0.14285714285714285 nse
- TITAN 2011-06-23 0.05 nse
- TATAMTRDVR 2011-09-12 0.2 nse
- ZEEL 2014-03-03 0.045454545454545456 nse