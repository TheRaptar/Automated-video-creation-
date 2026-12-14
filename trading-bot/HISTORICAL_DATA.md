# Free data before 2015 (probed from GitHub Actions, 14 December 2026)

Result table: `reports/history_probe.md` on the `workflow-reports` branch. Only sample dates were tested.

| Need | Source | Tested | Gaps and risks |
|---|---|---|---|
| Daily prices, including later-delisted stocks | NSE daily bhavcopy files | Downloaded for 1996, 2000, 2005, 2008, 2012, 2014 | Unadjusted. No ISIN in the 1996-2008 samples, so identity relies on symbol and rename files |
| Splits, bonuses, dividends | NSE corporate-actions web interface | Returned 242 records (1998), 829 (2005), 1816 (2012) | Completeness unchecked; text needs parsing; may refuse cloud servers |
| Delisted companies | NSE delisted.xlsx | 416 rows in the main sheet | Does not by itself give the final value to shareholders |
| Symbol renames | NSE symbolchange.csv | 1091 rows | Mergers and demergers need separate handling |
| Index constituents | NSE inclusion/exclusion log (already used) | In use | Only an April 2013 starting snapshot. Replaying backwards from it is untried |
| Index price and dividend yield | NSE daily index-close files | 2014 worked; 2000, 2008, 2012 samples missing | Older index history needs another source |
| Official total-return index | niftyindices.com | Blocked to the pipeline (earlier discovery) | A manual browser download may work (untried) |

## Proposed plan
1. Download bhavcopies (1996-2014) and corporate actions; cache them.
2. Build split/bonus-adjusted prices by ISIN/symbol; check them against Yahoo where both exist.
3. Add delisting treatment to the engine.
4. Extend membership backwards and test it against any older official list that can be found.
5. Keep this pre-2015 data **unused for tuning**: register hypotheses first, then test once.

Caveat: the four current strategies were designed after seeing later data, and older data is new to them only if no
setting is changed after looking at it.
