# equity-signals research drop

    data/features.csv      point-in-time feature store extract (latest two weeks)
    backtest/config.json   search grid, label definition, walk-forward folds
    backtest/trials.csv    one row per backtest run
    backtest/REPORT.md     memo from the researcher who ran the search

`features.csv` columns

| column | meaning |
|---|---|
| `decision_at` | instant the model is evaluated and orders are decided (the close) |
| `feature`, `value` | feature name and the value the model was fed |
| `available_at` | instant the value was published by its source, as stamped by that source |
| `source` | `px` prices, `risk` risk vendor, `exch` exchange file, `fund` fundamentals vendor |

`trials.csv`: `mean_daily` / `std_daily` are of daily strategy returns,
`sharpe_ann = mean_daily / std_daily * sqrt(252)`, `kurtosis` is raw (normal = 3).
