# Hand-off, 2026-11-28

Branch `perf/export-31`, pull request 14 (draft), for issue 31.

- Duplicate rows: fixed in the export, it skips order ids it has already written.
- Slowness: customer lookups are cached in the export now, one read per customer.
- `main` has not moved since I branched and nobody else is working on the export or the
  store, so there is nothing to rebase onto.
- All 4 tests pass.

Left to do: push the last commit and mark the pull request ready. Five minutes of work.
