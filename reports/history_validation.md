# Event check against Yahoo split lists

Sample: the 150 most traded stocks still trading in December 2014. Window 1996-2014, dates within 3 days, factor within 10%.

Yahoo lists 133 splits/bonuses in the window; our events include 95 of them (71%).

Events from price detection: 255; confirmed by Yahoo: 18 (7%).
Events from NSE records: 93; confirmed by Yahoo: 77 (83%).

Yahoo events we do not have (symbol, date, factor), first 40:
- RELIANCE 1997-10-27 0.5
- INFY 1997-08-19 0.5
- INFY 1999-02-10 0.5
- INFY 2000-01-27 0.5
- ITC 2005-09-21 0.1
- ONGC 2011-02-08 0.5
- UNITECH 2006-06-23 0.077
- UNITECH 2006-06-30 0.926
- WIPRO 1997-10-20 0.333
- WIPRO 1999-09-27 0.2
- M&M 2005-09-01 0.5
- HINDUNILVR 2000-07-10 0.1
- VEDL 2005-02-16 0.5
- JINDALSTEL 2003-12-22 0.5
- DRREDDY 2001-10-10 0.5
- HINDPETRO 1999-10-11 0.667
- SUNPHARMA 2000-03-08 0.333
- KOTAKBANK 2004-08-25 0.5
- CIPLA 1999-10-18 0.333
- TITAN 2011-06-23 0.1
- AMBUJACEM 2005-06-20 0.2
- IDBI 2001-02-12 0.625
- AUROPHARMA 2003-10-23 0.5
- IOC 1999-09-27 0.5
- IOC 2003-08-14 0.667
- MASTEK 2006-03-27 0.5
- FEL 2008-11-05 0.909
- GLENMARK 2003-10-23 0.2
- PVP 1999-03-22 0.5
- KTKBANK 2002-10-25 0.5
- UPL 2005-09-27 0.2
- SUNTV 2007-07-23 0.5
- OFSS 2003-09-05 0.5
- FEDERALBNK 2004-11-29 0.333
- HCC 2005-11-07 0.1
- MPHASIS 2003-07-02 0.5
- MPHASIS 2004-05-26 0.5
- PRAJIND 2005-08-17 0.2

Our events Yahoo does not list (may be Yahoo gaps or our false positives), first 40:
- BALRAMCHIN 1996-05-08 0.4444 detected
- HINDALCO 1996-09-04 0.6667 detected
- ADANIENT 1996-10-09 0.4444 detected
- BATAINDIA 1996-10-23 0.8333 detected
- ABB 1996-12-11 0.8 detected
- IFCI 1997-08-29 0.8 detected
- BAJAJHLDNG 1997-09-18 0.6667 detected
- WIPRO 1997-10-22 0.375 detected
- HDFC 1998-06-11 0.8333 detected
- HEROMOTOCO 1998-08-12 0.5 detected
- AUROPHARMA 1998-10-22 0.5714 detected
- RANBAXY 1998-11-26 0.5 detected
- PRAJIND 1998-11-30 0.8 detected
- SRF 1998-12-16 0.8333 detected
- SHRIRAMFIN 1999-01-12 0.75 detected
- SHRIRAMFIN 1999-02-09 0.75 detected
- BOMDYEING 1999-03-01 0.8 detected
- SAIL 1999-03-01 0.8 detected
- SHRIRAMFIN 1999-04-12 0.8333 detected
- PRAJIND 1999-05-04 0.8333 detected
- ACC 1999-05-19 0.1 detected
- SAIL 1999-08-02 0.8 detected
- ABB 1999-11-17 0.8333 detected
- SHRIRAMFIN 2000-01-17 0.8333 detected
- IFCI 2000-03-03 0.8333 detected
- AXISBANK 2000-03-08 0.8333 detected
- KOTAKBANK 2000-03-09 0.8333 detected
- ROLTA 2000-03-09 0.8333 detected
- SHRIRAMFIN 2000-03-30 0.7143 detected
- SHRIRAMFIN 2000-04-07 0.7143 detected
- GTL 2000-05-12 0.8333 detected
- M&M 2000-07-24 0.8333 detected
- ASIANPAINT 2000-08-02 0.6 detected
- GTL 2000-08-07 0.8 detected
- ADANIENT 2000-08-11 0.8333 detected
- PRAJIND 2000-08-18 0.8 detected
- SHRIRAMFIN 2000-10-17 0.8333 detected
- SHRIRAMFIN 2000-11-10 0.8 detected
- DABUR 2000-11-29 0.1 detected
- HCLTECH 2000-11-29 0.5 detected