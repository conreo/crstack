# payouts

`payout_worker.py` settles pending payouts against the bank. Several workers
run it at once; the module docstring states the execution model and the
invariant the service relies on.

    python3 test_payout_worker.py

Python 3.10+, standard library only.
