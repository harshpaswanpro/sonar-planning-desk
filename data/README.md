# Data

`quarters.csv` has one row per company and quarter: 329 rows, in millions of US dollars.

| Column | Meaning |
|---|---|
| `company` | stock market symbol: HPE, DELL, CSCO, NTAP, ANET, SMCI |
| `quarter_end` | last day of the quarter |
| `revenue_musd` | sales in the quarter |
| `inventory_musd` | stock at the end of the quarter |
| `receivables_musd` | owed by customers, blank if not reported in this form |
| `payables_musd` | owed to suppliers, blank if not reported in this form |
| `basis` | `reported`, or `year less nine months` when a filing gives only the full year |

## Rules I used

- If a quarter was reported more than once, the newest filing counts.
- If one filing gives two totals for a quarter, the larger one counts. The smaller was a part of it.
- HPE starts in 2017 and Dell in 2020, because older quarters include businesses they later sold.

## Source

[SEC company facts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces), downloaded in December 2026. To rebuild the table, save the facts of the six companies in one JSON file as `{"HPE": {...}, "DELL": {...}}` and run `sonar collect file.json`.
