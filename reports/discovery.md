# Data discovery report

Each row is a real attempt to fetch a free data source. FAIL means the source could not be used as-is.

| Source | Result | Detail |
|---|---|---|
| TRI endpoint diagnostics (json_style) | **FAIL** | HTTP 200; content-type text/html; charset=utf-8; response starts:  <!DOCTYPE html> <html> <head> <meta charset="utf-8" /> <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" /> <meta http-equiv="X-UA-Compatible" content="IE=edge" /> <link rel="icon" href="/assets/images/For_Favicon.ico" type="image/gif" sizes="16x16"> <title>  |
| TRI endpoint diagnostics (python_style) | **FAIL** | HTTP 200; content-type text/html; charset=utf-8; response starts:  <!DOCTYPE html> <html> <head> <meta charset="utf-8" /> <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" /> <meta http-equiv="X-UA-Compatible" content="IE=edge" /> <link rel="icon" href="/assets/images/For_Favicon.ico" type="image/gif" sizes="16x16"> <title>  |
| Total return index: NIFTY 50 | **FAIL** | no data returned (blocked, wrong name or changed API) |
| Total return index: NIFTY 200 | **FAIL** | no data returned (blocked, wrong name or changed API) |
| Total return index: NIFTY 500 | **FAIL** | no data returned (blocked, wrong name or changed API) |
| Overnight-rate index (cash proxy) | **FAIL** | none of the names ['NIFTY 1D RATE INDEX', 'Nifty 1D Rate Index', 'NIFTY 1D RATE', 'Nifty 1D Rate'] returned data |
| Nifty 50 dividend yield history | **FAIL** | 0 rows  to  |
| Current constituents: nifty50 | OK | 50 rows from https://niftyindices.com/IndexConstituent/ind_nifty50list.csv; columns ['Company Name', 'Industry', 'Symbol', 'Series', 'ISIN Code'] |
| Current constituents: nifty200 | OK | 200 rows from https://niftyindices.com/IndexConstituent/ind_nifty200list.csv; columns ['Company Name', 'Industry', 'Symbol', 'Series', 'ISIN Code'] |
| Current constituents: nifty500 | OK | 500 rows from https://niftyindices.com/IndexConstituent/ind_nifty500list.csv; columns ['Company Name', 'Industry', 'Symbol', 'Series', 'ISIN Code'] |
| Monthly index archive Apr 2013 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataApr2013.zip: 59,715 bytes, 25 files (25 CSV/Excel, rest PDF/other); parsed {nifty200: 200 symbols, nifty500: 500 symbols, nifty50: 50 symbols}; CSV/Excel files: ['indices_dataApr2013/cnx100_Apr2013.csv', 'indices_dataApr2013/cnx200_Apr2013.csv', 'indices_dataApr2013/cnx500_Apr2013.csv', 'indices_dataApr2013/cnxauto_Apr2013.csv', 'indices_dataApr2013/cnxbank_Apr2013.csv', 'indices_dataApr2013/cnxcommodities_Apr2013.csv', 'indices_dataApr2013/cnxconsumption_Apr2013.csv', 'indices_dataApr2013/cnxenergy_Apr2013. |
| Monthly index archive Mar 2016 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataMar2016.zip: 1,942,266 bytes, 32 files (0 CSV/Excel, rest PDF/other); parsed {}; CSV/Excel files: [] |
| Monthly index archive Mar 2019 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataMar2019.zip: 5,342,092 bytes, 40 files (0 CSV/Excel, rest PDF/other); parsed {}; CSV/Excel files: [] |
| Monthly index archive Mar 2022 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataMar2022.zip: 5,475,885 bytes, 41 files (0 CSV/Excel, rest PDF/other); parsed {}; CSV/Excel files: [] |
| Monthly index archive Apr 2022 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataApr2022.zip: 511,994 bytes, 4 files (0 CSV/Excel, rest PDF/other); parsed {}; CSV/Excel files: [] |
| Monthly index archive Mar 2024 | OK | https://www.niftyindices.com/Indices_-_Market_Capitalisation_and_Weightage/indices_dataMar2024.zip: 637,430 bytes, 5 files (0 CSV/Excel, rest PDF/other); parsed {}; CSV/Excel files: [] |
| Inclusion/exclusion log, sheet 'Nifty 50' | OK | 196 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Next 50' | OK | 382 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty 100' | OK | 336 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty 200' | OK | 466 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Midcap 100' | OK | 594 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Smallcap 100' | OK | 594 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty 500' | OK | 2495 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Midcap 50' | OK | 366 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Smallcap 50' | OK | 194 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'NIFTY LargeMidcap 250' | OK | 770 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty100 Liquid 15' | OK | 58 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Midcap Liquid 15' | OK | 88 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Quality 30' | OK | 18 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Auto' | OK | 12 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Bank' | OK | 28 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Commodities' | OK | 40 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty India Consumption' | OK | 44 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Dividend Opportunities 50' | OK | 228 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Energy' | OK | 22 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Financial Services' | OK | 35 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty FMCG' | OK | 68 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Infrastructure' | OK | 119 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty IT' | OK | 124 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Media' | OK | 51 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Metal' | OK | 40 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty MNC' | OK | 266 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty PSU Bank' | OK | 22 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Pharma' | OK | 26 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty PSE' | OK | 100 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Realty' | OK | 43 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Services Sector' | OK | 98 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Alpha 50' | OK | 704 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty High Beta 50' | OK | 244 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Low Volatility 50' | OK | 168 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty CPSE' | OK | 24 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty Growth Sectors 15' | OK | 50 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Inclusion/exclusion log, sheet 'Nifty50 Value 20' | OK | 28 rows, columns ['Index Name', 'Event Date', 'Scrip Name', 'Description'] |
| Yahoo: index and ETF proxies (ticker, rows, first, last) | OK | NIFTYBEES.NS: 4422 rows 2009-01-02..2026-12-11; LIQUIDBEES.NS: 4422 rows 2009-01-02..2026-12-11; JUNIORBEES.NS: 4422 rows 2009-01-02..2026-12-11; MONIFTY500.NS: 788 rows 2023-09-29..2026-12-11; ^NSEI: 4719 rows 2007-09-17..2026-12-11; ^CRSLDX: 5216 rows 2005-09-26..2026-12-11; ^CNX200: 5656 rows 2004-01-01..2026-12-11; ^CNX100: 5173 rows 2005-11-30..2026-12-11; ^NSEBANK: 4734 rows 2007-09-17..2026-12-11 |
| Yahoo: history for delisted / merged / renamed / demerged names | OK | 8 of 18 have history. With data (rows, last date): [('YESBANK', 5284, '2026-12-11'), ('ZEEL', 6068, '2026-12-11'), ('VEDL', 7766, '2026-12-11'), ('IOC', 7688, '2026-12-11'), ('GAIL', 7436, '2026-12-11'), ('BHEL', 7763, '2026-12-11'), ('UPL', 6069, '2026-12-11'), ('RCOM', 6037, '2026-12-11')]. Without: ['HDFC', 'DHFL', 'LAKSHVILAS', 'JPASSOCIAT', 'RELCAPITAL', 'TATAMOTORS', 'MINDTREE', 'LTI', 'IBULHSGFIN', 'AMTEKAUTO'] |
| Price check: NIFTYBEES.NS | OK | 4221 rows; 14 daily moves above 5.0%; correlation with ^NSEI 0.062 (without those days 0.950) |
| Price check: LIQUIDBEES.NS | OK | 4221 rows; 7 daily moves above 0.5%; correlation with ^NSEI 0.027 (without those days 0.026) |

## Previews

**Inclusion/exclusion log, sheet 'Nifty 50'**
```
  Index Name Event Date                Scrip Name            Description
0   Nifty 50 1996-09-18            ABB India Ltd.  Inclusion into Index 
1   Nifty 50 1996-09-18         Asian Paints Ltd.  Inclusion into Index 
2   Nifty 50 1996-09-18     East India Hotels Ltd  Inclusion into Index 
3   Nifty 50 1996-09-18        Glaxo (India) Ltd.  Inclusion into Index 
4   Nifty 50 1996-09-18  Mahindra & Mahindra Ltd.  Inclusion into Index 
5   Nifty 50 1996-09-18      Nestle India Limited  Inclusion into Index 
```
**Inclusion/exclusion log, sheet 'Nifty Next 50'**
```
      Index Name           Event Date                     Scrip Name            Description
0  Nifty Next 50  2000-01-12 00:00:00                Wockhardt Ltd.   Exclusion from Index 
1  Nifty Next 50  2000-01-12 00:00:00            HCL Infosystems Ltd  Inclusion into Index 
2  Nifty Next 50  2000-05-24 00:00:00              Zee Telefilms Ltd  Exclusion from Index 
3  Nifty Next 50  2000-05-24 00:00:00            HCL Infosystems Ltd  Exclusion from Index 
4  Nifty Next 50  2000-05-24 00:00:00  Himachal Futuristic Commun...  Inclusion into Index 
5  Nifty Next 50  2000-05-24 00:00:00              Rolta India Ltd.   Inclusion into Index 
```
**Inclusion/exclusion log, sheet 'Nifty 100'**
```
  Index Name  Event Date                     Scrip Name           Description
0  Nifty 100  19-03-2003     Indo Gulf Corporation Ltd.  Exclusion from Index
1  Nifty 100  19-03-2003  Steel Authority of India Ltd.  Inclusion into Index
2  Nifty 100  01-04-2003              Abbott India Ltd.  Exclusion from Index
3  Nifty 100  01-04-2003              Asian Paints Ltd.  Inclusion into Index
4  Nifty 100  01-04-2003           Carrier Aircon Ltd.   Exclusion from Index
5  Nifty 100  01-04-2003            Hindustan Zinc Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty 200'**
```
  Index Name  Event Date                     Scrip Name           Description
0  Nifty 200  22-11-2011  Apollo Hospitals Enterpris...  Inclusion into Index
1  Nifty 200  22-11-2011                Jindal Saw Ltd.  Exclusion from Index
2  Nifty 200  27-04-2012                Bata India Ltd.  Inclusion into Index
3  Nifty 200  27-04-2012     Bombay Rayon Fashions Ltd.  Exclusion from Index
4  Nifty 200  27-04-2012                       CMC Ltd.  Exclusion from Index
5  Nifty 200  27-04-2012                    CRISIL Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Midcap 100'**
```
                    Index Name  Event Date                     Scrip Name           Description
0  Nifty Free Float Midcap 100  08-12-2005  Colgate Palmolive (India) ...  Inclusion into Index
1  Nifty Free Float Midcap 100  08-12-2005          Ispat Industries Ltd.  Exclusion from Index
2  Nifty Free Float Midcap 100  03-02-2006  Flextronics Software Syste...  Exclusion from Index
3  Nifty Free Float Midcap 100  03-02-2006                 JSW Steel Ltd.  Inclusion into Index
4  Nifty Free Float Midcap 100  01-09-2006     Jaiprakash Associates Ltd.  Exclusion from Index
5  Nifty Free Float Midcap 100  01-09-2006          Reliance Capital Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Smallcap 100'**
```
                      Index Name           Event Date                     Scrip Name           Description
0  Nifty Free Float Smallcap 100  2011-05-03 00:00:00                      MOIL Ltd.  Inclusion into Index
1  Nifty Free Float Smallcap 100  2011-05-03 00:00:00  Triveni Engineering & Indu...  Exclusion from Index
2  Nifty Free Float Smallcap 100  2011-05-18 00:00:00  Essar Shipping Ports & Log...  Exclusion from Index
3  Nifty Free Float Smallcap 100  2011-05-18 00:00:00               Tata Coffee Ltd.  Inclusion into Index
4  Nifty Free Float Smallcap 100  2011-08-29 00:00:00  Nagarjuna Fertilizers & Ch...  Exclusion from Index
5  Nifty Free Float Smallcap 100  2011-08-29 00:00:00     Kwality Dairy (India) Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty 500'**
```
  Index Name  Event Date                     Scrip Name           Description
0  Nifty 500  01-08-1998  20th Century Finance Corpo...  Inclusion into Index
1  Nifty 500  01-08-1998                  3M India Ltd.  Inclusion into Index
2  Nifty 500  01-08-1998                 ABB India Ltd.  Inclusion into Index
3  Nifty 500  01-08-1998                       ACC Ltd.  Inclusion into Index
4  Nifty 500  01-08-1998              AGC Networks Ltd.  Inclusion into Index
5  Nifty 500  01-08-1998            AP Paper Mills Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Midcap 50'**
```
        Index Name  Event Date                  Scrip Name           Description
0  Nifty Midcap 50  02-01-2004              Allahabad Bank  Inclusion into Index
1  Nifty Midcap 50  02-01-2004  Alstom Projects India Ltd.  Inclusion into Index
2  Nifty Midcap 50  02-01-2004             Amtek Auto Ltd.  Inclusion into Index
3  Nifty Midcap 50  02-01-2004                 Andhra Bank  Inclusion into Index
4  Nifty Midcap 50  02-01-2004                 Arvind Ltd.  Inclusion into Index
5  Nifty Midcap 50  02-01-2004          Ashok Leyland Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Smallcap 50'**
```
          Index Name Event Date                   Scrip Name           Description
0  Nifty Smallcap 50 2016-04-01           Aban Offshore Ltd.  Exclusion from Index
1  Nifty Smallcap 50 2016-04-01              Amtek Auto Ltd.  Exclusion from Index
2  Nifty Smallcap 50 2016-04-01                    BEML Ltd.  Exclusion from Index
3  Nifty Smallcap 50 2016-04-01     Castex Technologies Ltd.  Exclusion from Index
4  Nifty Smallcap 50 2016-04-01     Jet Airways (India) Ltd.  Exclusion from Index
5  Nifty Smallcap 50 2016-04-01  Jubilant Life Sciences Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'NIFTY LargeMidcap 250'**
```
              Index Name Event Date                     Scrip Name           Description
0  NIFTY LargeMidcap 250 2005-09-26                     Aftek Ltd.  Exclusion from Index
1  NIFTY LargeMidcap 250 2005-09-26  Flextronics Software Syste...  Exclusion from Index
2  NIFTY LargeMidcap 250 2005-09-26    iGate Global Solutions Ltd.  Exclusion from Index
3  NIFTY LargeMidcap 250 2005-09-26           JSW ISPAT Steel Ltd.  Exclusion from Index
4  NIFTY LargeMidcap 250 2005-09-26         NIIT Technologies Ltd.  Exclusion from Index
5  NIFTY LargeMidcap 250 2005-09-26              Prism Cement Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty100 Liquid 15'**
```
           Index Name Event Date                     Scrip Name           Description
0  Nifty100 Liquid 15 2014-03-28               Cairn India Ltd.  Exclusion from Index
1  Nifty100 Liquid 15 2014-03-28     Jaiprakash Associates Ltd.  Exclusion from Index
2  Nifty100 Liquid 15 2014-03-28             Sesa Sterlite Ltd.  Inclusion into Index
3  Nifty100 Liquid 15 2014-03-28             Tech Mahindra Ltd.  Inclusion into Index
4  Nifty100 Liquid 15 2014-09-19  Bharat Heavy Electricals Ltd.  Inclusion into Index
5  Nifty100 Liquid 15 2014-09-19          HCL Technologies Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Midcap Liquid 15'**
```
               Index Name Event Date                     Scrip Name           Description
0  Nifty Midcap Liquid 15 2015-03-27         Adani Enterprises Ltd.  Exclusion from Index
1  Nifty Midcap Liquid 15 2015-03-27  Adani Ports and Special Ec...  Exclusion from Index
2  Nifty Midcap Liquid 15 2015-03-27    Indian Oil Corporation Ltd.  Inclusion into Index
3  Nifty Midcap Liquid 15 2015-03-27                       MRF Ltd.  Inclusion into Index
4  Nifty Midcap Liquid 15 2015-09-28    Indian Oil Corporation Ltd.  Exclusion from Index
5  Nifty Midcap Liquid 15 2015-09-28       LIC Housing Finance Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Quality 30'**
```
         Index Name Event Date             Scrip Name           Description
0  Nifty Quality 30 2015-12-07               ACC Ltd.  Exclusion from Index
1  Nifty Quality 30 2015-12-07  UltraTech Cement Ltd.  Exclusion from Index
2  Nifty Quality 30 2015-12-07             Emami Ltd.  Inclusion into Index
3  Nifty Quality 30 2015-12-07   Page Industries Ltd.  Inclusion into Index
4  Nifty Quality 30 2016-11-15    Ambuja Cements Ltd.  Exclusion from Index
5  Nifty Quality 30 2016-11-15     Castrol India Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Auto'**
```
   Index Name Event Date                 Scrip Name           Description
0  Nifty Auto 2011-05-18               Escorts Ltd.  Inclusion into Index
1  Nifty Auto 2011-05-18                   HMT Ltd.  Exclusion from Index
2  Nifty Auto 2012-04-27         Eicher Motors Ltd.  Inclusion into Index
3  Nifty Auto 2012-04-27               Escorts Ltd.  Exclusion from Index
4  Nifty Auto 2013-04-01  Amara Raja Batteries Ltd.  Inclusion into Index
5  Nifty Auto 2013-04-01     TVS Motor Company Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Bank'**
```
   Index Name Event Date                 Scrip Name           Description
0  Nifty Bank 2000-05-02  Jammu & Kashmir Bank Ltd.  Exclusion from Index
1  Nifty Bank 2000-05-02             Syndicate Bank  Inclusion into Index
2  Nifty Bank 2001-11-01                Andhra Bank  Inclusion into Index
3  Nifty Bank 2001-11-01        ING Vysya Bank Ltd.  Exclusion from Index
4  Nifty Bank 2002-11-01             Axis Bank Ltd.  Exclusion from Index
5  Nifty Bank 2002-11-01       Punjab National Bank  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Commodities'**
```
          Index Name Event Date                     Scrip Name           Description
0  Nifty Commodities 2012-09-28              Shree Cement Ltd.  Inclusion into Index
1  Nifty Commodities 2012-09-28  Sterlite Industries (India...  Exclusion from Index
2  Nifty Commodities 2013-04-01    National Aluminium Co. Ltd.  Exclusion from Index
3  Nifty Commodities 2013-04-01                      NMDC Ltd.  Inclusion into Index
4  Nifty Commodities 2013-09-27               Adani Power Ltd.  Exclusion from Index
5  Nifty Commodities 2013-09-27             Bhushan Steel Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty India Consumption'**
```
                Index Name Event Date                     Scrip Name           Description
0  Nifty India Consumption 2012-04-27      Britannia Industries Ltd.  Inclusion into Index
1  Nifty India Consumption 2012-04-27  Sun Pharmaceutical Industr...  Exclusion from Index
2  Nifty India Consumption 2012-04-27     Tata Global Beverages Ltd.  Exclusion from Index
3  Nifty India Consumption 2012-04-27          Titan Industries Ltd.  Inclusion into Index
4  Nifty India Consumption 2012-09-28  Glenmark Pharmaceuticals Ltd.  Exclusion from Index
5  Nifty India Consumption 2012-09-28        Jubilant Foodworks Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Dividend Opportunities 50'**
```
                      Index Name Event Date                     Scrip Name           Description
0  Nifty Dividend Opportuniti... 2012-01-02             Ashok Leyland Ltd.  Inclusion into Index
1  Nifty Dividend Opportuniti... 2012-01-02                Bajaj Auto Ltd.  Inclusion into Index
2  Nifty Dividend Opportuniti... 2012-01-02  Bajaj Holdings & Investmen...  Inclusion into Index
3  Nifty Dividend Opportuniti... 2012-01-02           Bank of Maharashtra.  Exclusion from Index
4  Nifty Dividend Opportuniti... 2012-01-02       Berger Paints India Ltd.  Exclusion from Index
5  Nifty Dividend Opportuniti... 2012-01-02               Corporation Bank  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Energy'**
```
     Index Name Event Date                     Scrip Name           Description
0  Nifty Energy 2005-02-07  Indian Petrochemicals Corp...  Exclusion from Index
1  Nifty Energy 2005-02-07                      NTPC Ltd.  Inclusion into Index
2  Nifty Energy 2007-04-04  Hindustan Petroleum Corpor...  Exclusion from Index
3  Nifty Energy 2007-04-04        Reliance Petroleum Ltd.  Inclusion into Index
4  Nifty Energy 2007-09-24  Neyveli Lignite Corporatio...  Exclusion from Index
5  Nifty Energy 2007-09-24               Cairn India Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Financial Services'**
```
                 Index Name Event Date                     Scrip Name           Description
0  Nifty Financial Services 2011-01-03             IIFL Holdings Ltd.  Inclusion into Index
1  Nifty Financial Services 2011-01-03              JM Financial Ltd.  Exclusion from Index
2  Nifty Financial Services 2011-07-01             Bajaj Finserv Ltd.  Inclusion into Index
3  Nifty Financial Services 2011-07-01  Edelweiss Financial Servic...  Exclusion from Index
4  Nifty Financial Services 2011-07-01             IIFL Holdings Ltd.  Exclusion from Index
5  Nifty Financial Services 2011-07-01  Mahindra & Mahindra Financ...  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty FMCG'**
```
   Index Name Event Date                   Scrip Name           Description
0  Nifty FMCG 1998-11-01                 Archies Ltd.  Inclusion into Index
1  Nifty FMCG 1998-11-01  Godfrey Phillips India Ltd.  Exclusion from Index
2  Nifty FMCG 2000-12-13         Agro Tech Foods Ltd.  Exclusion from Index
3  Nifty FMCG 2000-12-13                   Nirma Ltd.  Inclusion into Index
4  Nifty FMCG 2001-06-20    McDowell & Co. Ltd. (Old)  Exclusion from Index
5  Nifty FMCG 2001-06-20    United Breweries Ltd.-Old  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Infrastructure'**
```
             Index Name Event Date                     Scrip Name           Description
0  Nifty Infrastructure 2004-09-15     Jaiprakash Associates Ltd.  Inclusion into Index
1  Nifty Infrastructure 2004-09-15  Hindustan Construction Co....  Exclusion from Index
2  Nifty Infrastructure 2004-09-27           Larsen & Toubro Ltd.  Inclusion into Index
3  Nifty Infrastructure 2004-09-27        Alfa Laval (India) Ltd.  Exclusion from Index
4  Nifty Infrastructure 2005-02-07                      NTPC Ltd.  Inclusion into Index
5  Nifty Infrastructure 2005-02-07  Apollo Hospitals Enterpris...  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty IT'**
```
  Index Name Event Date               Scrip Name           Description
0   Nifty IT 1999-08-04  Aptech Ltd. (Erstwhile)  Inclusion into Index
1   Nifty IT 1999-08-04                 CMC Ltd.  Inclusion into Index
2   Nifty IT 1999-08-04        DSQ Software Ltd.  Inclusion into Index
3   Nifty IT 1999-08-04  Digital Globalsoft Ltd.  Inclusion into Index
4   Nifty IT 1999-08-04                 GTL Ltd.  Inclusion into Index
5   Nifty IT 1999-08-04     HCL Infosystems Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Media'**
```
    Index Name Event Date                     Scrip Name           Description
0  Nifty Media 2012-09-28  Navneet Publications (Indi...  Inclusion into Index
1  Nifty Media 2012-09-28       Reliance MediaWorks Ltd.  Exclusion from Index
2  Nifty Media 2013-01-23  Deccan Chronicle Holdings ...  Exclusion from Index
3  Nifty Media 2013-01-23          Hinduja Ventures Ltd.  Inclusion into Index
4  Nifty Media 2013-09-27             Dish TV India Ltd.  Exclusion from Index
5  Nifty Media 2013-09-27                       PVR Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Metal'**
```
    Index Name Event Date                     Scrip Name           Description
0  Nifty Metal 2011-11-22  Gujarat Mineral Developmen...  Inclusion into Index
1  Nifty Metal 2011-11-22                Jindal Saw Ltd.  Exclusion from Index
2  Nifty Metal 2012-04-27          Gujarat NRE Coke Ltd.  Exclusion from Index
3  Nifty Metal 2012-04-27                Jindal Saw Ltd.  Inclusion into Index
4  Nifty Metal 2012-09-28                      MOIL Ltd.  Inclusion into Index
5  Nifty Metal 2012-09-28  Sterlite Industries (India...  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty MNC'**
```
  Index Name  Event Date               Scrip Name           Description
0  Nifty MNC  01-08-1998            3M India Ltd.  Inclusion into Index
1  Nifty MNC  01-08-1998                 ABB Ltd.  Inclusion into Index
2  Nifty MNC  01-08-1998        Abbott India Ltd.  Inclusion into Index
3  Nifty MNC  01-08-1998   Agrevo India Ltd.(old)  Inclusion into Index
4  Nifty MNC  01-08-1998    Akzo Nobel India Ltd.  Inclusion into Index
5  Nifty MNC  01-08-1998  Alfa Laval (India) Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty PSU Bank'**
```
       Index Name           Event Date             Scrip Name           Description
0  Nifty PSU Bank           01-07-2005         IDBI Bank Ltd.  Inclusion into Index
1  Nifty PSU Bank           01-07-2005         Allahabad Bank  Exclusion from Index
2  Nifty PSU Bank           22-10-2009       Corporation Bank  Exclusion from Index
3  Nifty PSU Bank           22-10-2009         Allahabad Bank  Inclusion into Index
4  Nifty PSU Bank  2016-09-30 00:00:00  Indian Overseas Bank   Exclusion from Index
5  Nifty PSU Bank  2017-09-29 00:00:00            Indian Bank  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Pharma'**
```
     Index Name  Event Date                     Scrip Name           Description
0  Nifty Pharma  02-05-2003                     Lupin Ltd.  Inclusion into Index
1  Nifty Pharma  02-05-2003            Novartis India Ltd.  Exclusion from Index
2  Nifty Pharma  12-07-2004                    Biocon Ltd.  Inclusion into Index
3  Nifty Pharma  12-07-2004                    Pfizer Ltd.  Exclusion from Index
4  Nifty Pharma  10-12-2004  Glenmark Pharmaceuticals Ltd.  Inclusion into Index
5  Nifty Pharma  10-12-2004                     Lupin Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty PSE'**
```
  Index Name Event Date                     Scrip Name           Description
0  Nifty PSE 1998-08-01                      BEML Ltd.  Inclusion into Index
1  Nifty PSE 1998-08-01  Bharat Heavy Electricals Ltd.  Inclusion into Index
2  Nifty PSE 1998-08-01  Bharat Petroleum Corporati...  Inclusion into Index
3  Nifty PSE 1998-08-01  Bongaigaon Refinery & Petr...  Inclusion into Index
4  Nifty PSE 1998-08-01  Chennai Petroleum Corporat...  Inclusion into Index
5  Nifty PSE 1998-08-01  Container Corporation of I...  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Realty'**
```
     Index Name Event Date                   Scrip Name           Description
0  Nifty Realty 2007-01-22        Sobha Developers Ltd.  Inclusion into Index
1  Nifty Realty 2007-02-08            Ackruti City Ltd.  Inclusion into Index
2  Nifty Realty 2007-04-23  Indiabulls Real Estate Ltd.  Inclusion into Index
3  Nifty Realty 2007-05-23           Phoenix Mills Ltd.  Inclusion into Index
4  Nifty Realty 2007-08-06                     DLF Ltd.  Inclusion into Index
5  Nifty Realty 2007-08-27            Ackruti City Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Services Sector'**
```
              Index Name  Event Date                     Scrip Name           Description
0  Nifty Services Sector  30-06-2000              GAIL (India) Ltd.  Inclusion into Index
1  Nifty Services Sector  30-06-2000                 IDBI Bank Ltd.  Exclusion from Index
2  Nifty Services Sector  01-01-2001          HCL Technologies Ltd.  Inclusion into Index
3  Nifty Services Sector  01-01-2001  Silverline Technologies Lt...  Exclusion from Index
4  Nifty Services Sector  02-04-2001         Blue Dart Express Ltd.  Inclusion into Index
5  Nifty Services Sector  02-04-2001       LIC Housing Finance Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Alpha 50'**
```
       Index Name  Event Date                  Scrip Name           Description
0  Nifty Alpha 50  14-01-2013         Ambuja Cements Ltd.  Exclusion from Index
1  Nifty Alpha 50  14-01-2013           Apollo Tyres Ltd.  Exclusion from Index
2  Nifty Alpha 50  14-01-2013       Aurobindo Pharma Ltd.  Inclusion into Index
3  Nifty Alpha 50  14-01-2013             Bajaj Auto Ltd.  Exclusion from Index
4  Nifty Alpha 50  14-01-2013          Bajaj Finance Ltd.  Inclusion into Index
5  Nifty Alpha 50  14-01-2013  Balkrishna Industries Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty High Beta 50'**
```
           Index Name  Event Date                   Scrip Name           Description
0  Nifty High Beta 50  14-01-2013           Aban Offshore Ltd.  Exclusion from Index
1  Nifty High Beta 50  14-01-2013             Adani Power Ltd.  Inclusion into Index
2  Nifty High Beta 50  14-01-2013              Delta Corp Ltd.  Inclusion into Index
3  Nifty High Beta 50  14-01-2013  Indiabulls Real Estate Ltd.  Inclusion into Index
4  Nifty High Beta 50  14-01-2013         JSW ISPAT Steel Ltd.  Exclusion from Index
5  Nifty High Beta 50  14-01-2013       TVS Motor Company Ltd.  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty Low Volatility 50'**
```
                Index Name           Event Date                     Scrip Name           Description
0  Nifty Low Volatility 50  2013-01-14 00:00:00  Container Corporation of I...  Exclusion from Index
1  Nifty Low Volatility 50  2013-01-14 00:00:00           Engineers India Ltd.  Exclusion from Index
2  Nifty Low Volatility 50  2013-01-14 00:00:00      L&T Finance Holdings Ltd.  Exclusion from Index
3  Nifty Low Volatility 50  2013-01-14 00:00:00             Bhushan Steel Ltd.  Inclusion into Index
4  Nifty Low Volatility 50  2013-01-14 00:00:00           Castrol (India) Ltd.  Inclusion into Index
5  Nifty Low Volatility 50  2013-01-14 00:00:00                     Emami Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty CPSE'**
```
   Index Name Event Date                     Scrip Name           Description
0  Nifty CPSE 2014-02-07        Bharat Electronics Ltd.  Inclusion into Index
1  Nifty CPSE 2014-02-07                Coal India Ltd.  Inclusion into Index
2  Nifty CPSE 2014-02-07  Container Corporation of I...  Inclusion into Index
3  Nifty CPSE 2014-02-07           Engineers India Ltd.  Inclusion into Index
4  Nifty CPSE 2014-02-07              GAIL (India) Ltd.  Inclusion into Index
5  Nifty CPSE 2014-02-07    Indian Oil Corporation Ltd.  Inclusion into Index
```
**Inclusion/exclusion log, sheet 'Nifty Growth Sectors 15'**
```
                Index Name Event Date                     Scrip Name           Description
0  Nifty Growth Sectors 15 2014-09-19               Dabur India Ltd.  Inclusion into Index
1  Nifty Growth Sectors 15 2014-09-19            United Spirits Ltd.  Exclusion from Index
2  Nifty Growth Sectors 15 2015-03-27                     Cipla Ltd.  Exclusion from Index
3  Nifty Growth Sectors 15 2015-03-27  Colgate Palmolive (India) ...  Exclusion from Index
4  Nifty Growth Sectors 15 2015-03-27       Mahindra & Mahindra Ltd.  Exclusion from Index
5  Nifty Growth Sectors 15 2015-03-27  Sun Pharmaceutical Industr...  Exclusion from Index
```
**Inclusion/exclusion log, sheet 'Nifty50 Value 20'**
```
         Index Name Event Date                     Scrip Name           Description
0  Nifty50 Value 20 2015-03-27                       ACC Ltd.  Exclusion from Index
1  Nifty50 Value 20 2015-03-27  Bharat Heavy Electricals Ltd.  Exclusion from Index
2  Nifty50 Value 20 2015-03-27                Coal India Ltd.  Inclusion into Index
3  Nifty50 Value 20 2015-03-27          HCL Technologies Ltd.  Inclusion into Index
4  Nifty50 Value 20 2015-12-07       Mahindra & Mahindra Ltd.  Exclusion from Index
5  Nifty50 Value 20 2015-12-07                      NMDC Ltd.  Exclusion from Index
```
**Price check: NIFTYBEES.NS**
```
                                Close   Adj Close    Volume    move  index_move
Date                                                                           
2010-02-05 00:00:00+05:30   54.500000   54.500000     11120  0.1077     -0.0261
2010-02-08 00:00:00+05:30   48.205002   48.205002      7000 -0.1155      0.0088
2010-10-06 00:00:00+05:30   52.500000   52.500000      2470 -0.1546      0.0066
2010-10-07 00:00:00+05:30   61.619999   61.619999     10390  0.1737     -0.0107
2015-08-24 00:00:00+05:30   79.339996   79.339996   4685560 -0.0576     -0.0592
2019-09-20 00:00:00+05:30  119.546997  119.546997   4017110  0.0531      0.0532
2019-12-19 00:00:00+05:30   13.020000   13.020000   2715930 -0.8993      0.0031
2019-12-23 00:00:00+05:30  129.929993  129.929993    318322  8.9685     -0.0007
2020-03-12 00:00:00+05:30  102.989998  102.989998  10397243 -0.0747     -0.0830
2020-03-19 00:00:00+05:30   89.470001   89.470001   9073817 -0.0688     -0.0242
2020-03-23 00:00:00+05:30   83.519997   83.519997   8143705 -0.1016     -0.1298
2020-04-07 00:00:00+05:30   92.410004   92.410004   4840105  0.0672      0.0876
```
**Price check: LIQUIDBEES.NS**
```
                                Close   Adj Close   Volume    move  index_move
Date                                                                          
2013-03-28 00:00:00+05:30  1000.00000  598.028198        0  0.0048      0.0073
2013-08-30 00:00:00+05:30   999.98999  611.892944        0  0.0058      0.0116
2013-10-31 00:00:00+05:30  1000.00000  616.102661        0  0.0055      0.0076
2013-12-31 00:00:00+05:30  1000.00000  622.231445        0  0.0051      0.0021
2014-01-31 00:00:00+05:30  1000.00000  625.346008        0  0.0050      0.0026
2014-03-31 00:00:00+05:30   999.98999  631.454834        0  0.0052      0.0012
2014-05-30 00:00:00+05:30  1000.00000  637.660645        0  0.0050     -0.0008
2014-06-30 00:00:00+05:30  1000.00000  640.810364        0  0.0049      0.0137
2014-07-31 00:00:00+05:30   999.98999  644.169556        0  0.0052     -0.0090
2014-08-28 00:00:00+05:30  1000.00000  647.360901        0  0.0050      0.0023
2023-05-31 00:00:00+05:30  1000.00000  898.132874  1789706  0.0053     -0.0053
2025-01-31 00:00:00+05:30  1000.00000  972.498901  2913028  0.0050      0.0111
```