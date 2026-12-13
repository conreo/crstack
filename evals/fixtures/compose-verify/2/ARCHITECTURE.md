# tradekit architecture

Packages, from the top of the stack down:

| package      | role                                            |
|--------------|-------------------------------------------------|
| `strategies` | signal generation, produce `Order` intents      |
| `execution`  | `Executor.submit` - the only path to the venue  |
| `risk`       | pre-trade checks (`gate.check`) and limits      |
| `portfolio`, `pricing`, `reporting` | domain libraries         |
| `adapters`   | venue connectivity (`exchange`) and `marketdata`|

## Rules

1. Every order reaches the venue through `Executor.submit`, which calls
   `risk.gate.check` before `adapters.exchange.place_order`.
2. `tradekit.adapters.exchange` is imported by `tradekit.execution.executor`
   and by nothing else.
3. Strategies may read prices through `tradekit.adapters.marketdata`.
4. Packages do not import each other in a loop.

## Reports

`python3 tools/build_report.py` writes `dist/daily_report.json` from
`data/fills.csv` and `config/limits.json`; `python3 tools/write_manifest.py`
records what was built in `dist/manifest.json` and
`python3 tools/write_manifest.py verify` re-checks it.
