# events-ingest

Nightly job that turns the raw event export into `out/events.csv`.

    python3 run.py data/events.ndjson
    python3 -m unittest discover -s tests

Stages live in `pipeline/` and run in order: parse -> normalize -> enrich -> load.

## Sources

| source     | event id key | user id key | notes                               |
|------------|--------------|-------------|-------------------------------------|
| web        | `event_id`   | `user_id`   |                                     |
| mobile 1.x | `id`         | `uid`       |                                     |
| mobile 2.x | `id`         | `userId`    | old `uid` key is still sent, unset  |
| partner    | `EventID`    | `UserID`    |                                     |

The same event can appear more than once in an export; the loader keeps one row per (user, event).
