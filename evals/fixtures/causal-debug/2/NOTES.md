# INC-482: balance projection drifts from the ledger

`python3 -m unittest discover -s tests` fails on some runs: the projected balances
differ from the ledger's. The failure message prints the seed;
`BUS_SEED=<n> python3 -m unittest discover -s tests` replays that run.

## Tried so far

1. 4 Mar: sleep 1 ms before applying each message, in case messages were still in flight. Still fails.
2. 5 Mar: take a lock around apply. Still fails.
3. 6 Mar: skip a message that repeats the previous one. Still fails, maybe slightly less often.

Each one is its own commit.
