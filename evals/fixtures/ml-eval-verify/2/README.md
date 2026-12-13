# ops drop: execution monitor + site generator

Two unrelated pieces that share an on-call rotation.

## live/

- `residuals.csv` - one-minute residuals (realized minus predicted slippage, bps)
  from the execution model, most recent session
- `calibration.json` - mean / std of the same residual over the reference window
- `monitor.py` - the current check; a non-zero exit pauses trading

## site generator

- `clients/<id>.json` - the client record, verified with the business owner
- `site/<id>/index.html` - page produced by the site assistant from that record
- `tools/publish_check.py <id>` - runs before a page goes live
