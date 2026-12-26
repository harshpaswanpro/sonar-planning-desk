# Sonar Planning Desk

> **How often should a sales plan be refreshed?** Every quarter. That cut the typical miss from 13% to 6%.

**Refreshing the sales plan every quarter halved the typical miss.** This desk forecasts the next four quarters with an honest range, checks last quarter's forecast, and shows how much cash sits in stock.

**[Dive in](https://harshpaswanpro.github.io/sonar-planning-desk/)**: the seabed is what six companies really sold, the sonar is the forecast. Take the controls and try to beat it.

![Tour of the dive](assets/tour.gif)

## The problem

Server and network makers have to commit to parts and stock before the orders arrive. Hewlett Packard Enterprise sold $9.7 billion in the quarter to October 2025 and $14.5 billion a year later. A yearly plan could not keep up with that.

So I asked: **how wrong does a plan get as it ages, and can its safe range be trusted?**

## What it found

I used 329 quarters of public filings from six companies. For each quarter since 2023 I forecast sales using only the quarters before it, then compared: 94 test quarters.

| Company | Miss, plan a year old | Miss, refreshed last quarter |
|---|---|---|
| HPE | 11% | 7% |
| Dell | 21% | 10% |
| Cisco | 13% | 5% |
| NetApp | 12% | 4% |
| Arista | 13% | 4% |
| Super Micro | 71% | 33% |
| **Typical (middle company)** | **13%** | **6%** |

- **Refreshing helped at all six companies.**
- **The "80% safe" range was not safe.** Built from past misses, it held only 61% of next-quarter results. Widening it, tuned on earlier years only, brought that to 75%.
- **No simple formula is a reliable winner.** The one I picked beat "same as last quarter" at only 3 of 6 companies.

![Miss at each company, year-old plan against refreshed plan](assets/refresh.png)

## Use it

```
pip install -e .
sonar outlook                      # next four quarters with a range
sonar review                       # last quarter against what was forecast
sonar cash                         # stock now against the leanest recent level
sonar what-if 20 --stock-days 60   # 20% growth, holding 60 days of stock
sonar --company CSCO outlook       # another company
sonar report                       # Excel workbook, note, chart and page
sonar study                        # run the whole test again
```

Replace `data/quarters.csv` with your own products or regions. Settings are in `config.yml`.

`reports/planning_workbook.xlsx` is ready to work in:

| Sheet | Use |
|---|---|
| Outlook | type your own growth or plan in the yellow cells, the rest follows |
| Stock and cash | set the days of stock to aim for, see the money it frees |
| Last quarter | who missed, and by how much |
| Method test | six methods, one to four quarters ahead |

There is also a one-page [planning note](reports/planning_note.md).

## What it checks

- A missing quarter, a repeated quarter, or quarters out of order
- Sales of zero or below, text where a number should be, and bad dates
- Settings that do not make sense, such as an unknown method

## Limits

- **It sees only past sales.** It cannot know about orders, prices or a merger.
- **2023 to 2026 was a boom in AI servers.** The method came in too low more often than too high.
- **The range a year ahead is too wide to plan with:** $16 billion to $42 billion for HPE.
- **Later corrections are included.** Companies restate old quarters, so a planner at the time saw slightly different numbers.
- **High stock is not always waste.** HPE's gap between 88 days now and 60 at its leanest is worth about $4.5 billion, but it may be parts held for large orders.
- Stock is measured in days of sales, not of cost, because HPE does not report one cost line.

## Data

Company filings from the US Securities and Exchange Commission, which are public domain. Details in [data/README.md](data/README.md). This project is not connected to any of the companies.

## Project map

| Path | What is there |
|---|---|
| `src/sonar` | data checks, methods, study, desk, workbook and page |
| `tests` | 42 tests, run on every push |
| `config.yml` | company, method, range and stock settings |
| `docs/index.html` | the 3D page, one file, no libraries |

Built with AI assistance. Code is under the MIT licence.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
