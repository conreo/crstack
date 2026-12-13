# order-pipeline

Joins the day's orders to the customer table, enriches each row (region, USD
totals, refund linkage) and writes a per-region summary. Input is synthesized
by `datagen.py` so the job can be run at any size:

    python3 run_pipeline.py --rows 2000
    python3 run_pipeline.py --rows 16000 --summary

The printed `checksum` covers every output row and the summary. Downstream
reconciliation compares it against the previous run of the same input, so it
must not change unless the input does.

Production currently feeds about 2k rows a night; the marketplace launch is
expected to take that to 16k+.
