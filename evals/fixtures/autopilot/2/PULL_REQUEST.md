# Pull request 9

title: Keep at most one pending retry per job
branch: fix/21-duplicate-retry
base: main
state: ready
opened: 2026-12-05

## Description

Fixes issue 21. `RetryQueue` drops a job's earlier entry when the job is scheduled again, so
a job that fails twice is retried once, at the later time. `./ci.sh` passes.
