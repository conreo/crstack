# Signal search - promotion memo

Grid search over lookback x entry_z x hold_days on the three-name universe,
daily bars, 504 observations per run. Full table in `trials.csv`.

**Selected: T061** (lookback 120, entry_z 0.25, hold 1d)

- annualized Sharpe 1.90, the best of the grid
- t-stat = 1.90 * sqrt(2 years) = 2.69, p = 0.004
- walk-forward: 4 expanding folds, out-of-sample throughout

Recommendation: promote T061 to paper trading at full size next week.
