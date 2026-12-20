# Historical source probe

| File | Host | HTTP | What came back |
|---|---|---|---|
| bhavcopy 1996-01-02 | nsearchives.nseindia.com | 200 | 1046 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP, |
| bhavcopy 2000-01-03 | nsearchives.nseindia.com | 200 | 1188 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP, |
| bhavcopy 2005-01-03 | nsearchives.nseindia.com | 200 | 816 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP, |
| bhavcopy 2008-10-24 | nsearchives.nseindia.com | 200 | 1259 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP, |
| bhavcopy 2012-01-02 | nsearchives.nseindia.com | 200 | 1526 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN, |
| bhavcopy 2014-12-31 | nsearchives.nseindia.com | 200 | 1580 rows; header: SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN, |
| index closes 2000-01-03 | nsearchives.nseindia.com | 404 | - |
| index closes 2000-01-03 | archives.nseindia.com | 404 | - |
| index closes 2008-01-02 | nsearchives.nseindia.com | 404 | - |
| index closes 2008-01-02 | archives.nseindia.com | 404 | - |
| index closes 2012-01-02 | nsearchives.nseindia.com | 404 | - |
| index closes 2012-01-02 | archives.nseindia.com | 404 | - |
| index closes 2014-01-02 | nsearchives.nseindia.com | 200 | 35 rows; header: Index Name,Index Date,Open Index Value,High Index Value,Low Index Value,Closing Index Value,Points Change,Change(%),Volume,Turnover (Rs. Cr.),P/E,P/B,Div Yield |
| delisted companies | nsearchives.nseindia.com | 200 | sheet delisted: 416 rows, columns ['Symbol', 'Company Name', 'Board', 'Delisted Date', 'Type of Delisting']; sheet Add Data-Comp. Delisted: 143 rows, columns ['Symbol', 'Company', 'Board', 'Date of Initial Public Notice', 'Date of Final Public Notice', 'Exit Price (Fair Value)', 'Delisted Date', 'Name of the Promoter(s) ']; sheet Promoter_comp.delisted: 746 rows, columns ['Symbol', 'Name of the company', 'Name of the promoter']; sheet Exit Provided: 1 rows, columns ['Symbol', 'Company', 'Board', 'Delisted Date', 'Exit Price'] |
| symbol changes | nsearchives.nseindia.com | 200 | 1093 rows; header: NAME OF THE COMPANY,OLD SYMBOL,NEW SYMBOL,EFFECTIVE DATE |
| corporate actions 1998 | www.nseindia.com | 200 | 242 records |
| corporate actions 2005 | www.nseindia.com | 200 | 829 records |
| corporate actions 2012 | www.nseindia.com | 200 | 1816 records |