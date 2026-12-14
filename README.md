# Where do specimens miss the turnaround target?

A reproducible SQLite audit of **2,416 synthetic rows** from a fictional laboratory. The generator adds a 22-minute delay to night chemistry to check whether the analysis can recover a known problem. All times and targets are illustrative.

| Bench | Shift | Valid specimens | Late | Late share | 90th percentile |
|---|---|---:|---:|---:|---:|
| Chemistry | Night | 575 | 209 | 36.3% | 114 min |
| Chemistry | Day | 582 | 56 | 9.6% | 90 min |
| Haematology | Night | 577 | 61 | 10.6% | 61 min |
| Haematology | Day | 597 | 66 | 11.1% | 63 min |

Chemistry shows a 26.7 percentage point night–day gap. Haematology changes little. With real data I would check timestamps, sample volumes and instrument downtime before attributing the delay to staffing.

## Run and inspect

From the project root with Python 3.12 and SQLite 3.38+, run `python audit.py` and `python -m unittest -v`. Open [results/dashboard.html](results/dashboard.html) locally or inspect the [daily CSV](results/daily.csv). No additional Python libraries are required.

The clock starts at receipt. Day starts at 08:00 and night at 20:00. Results released exactly at the target pass. Targets are 90 minutes for chemistry and 60 for haematology. The query uses elapsed seconds across midnight and the nearest-rank 90th percentile.

Of 2,416 rows, 32 were duplicate entries, 23 had impossible release times and 30 were pending. The remaining 2,331 form the completed denominator. All copies of a repeated accession are quarantined. Pending work needs a separate backlog report because excluding it can make recent performance look better.

## Rebuild the view in Power BI

Import results/daily.csv as a table named daily. Set day to Date and n and breaches to Whole Number. Create this measure and format as a percentage.

```dax
Late share = DIVIDE(SUM(daily[breaches]), SUM(daily[n]))
```

Plot day against Late share with shift as the legend and bench as a slicer. Check the unfiltered result against 392 / 2,331. Averaging daily percentages gives small and large days equal weight. Use performance.csv for bench-level percentiles because they cannot be reconstructed from daily totals.
