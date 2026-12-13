# shop-statements

    python3 seed.py     # builds shop.db (also done automatically on first use)
    python3 bench.py    # replays 200 statement requests, prints latency

- `service.py` - the statement endpoint (`customer_statement`)
- `textfmt.py` - text formatting helper used for each statement line
- `seed.py` - schema and demo data (SQLite)
- `docs/PROPOSAL.md` - open proposal for speeding the endpoint up; needs a decision
