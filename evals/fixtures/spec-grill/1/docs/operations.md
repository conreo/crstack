# Operations

- One SQLite file per deployment (`data/app.db`, WAL mode), copied to object storage every night.
- About 4,100 accounts in production, roughly 600 of them on Pro.
- Schema changes are numbered SQL files in `migrations/`, applied in order at process start
  (`app.db.migrate`). A file that has been applied is never edited.
- Rollback means redeploying the previous build against the same database file. A migration
  therefore must not remove or repurpose anything the previous build reads or writes.
- Deletes are soft (`deleted_at`); a weekly job purges rows deleted more than 30 days ago.
- Card payments go through the payment provider's hosted checkout; we store only the plan and renewal date.
