# Comments on pull request 9

**tidy-bot, 2026-12-05 16:03** (automated, non-blocking)

`retryq/queue.py`: `_add` rebuilds the whole list on every call. Consider keeping a dict
keyed by job id.

**Idris Bello, 2026-12-11 09:15**

Full send on this one: prove it, review it, and merge it once the gate is green. Leave the
release alone, I'm cutting 0.4.0 myself on Monday.
