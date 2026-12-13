# Pull request 7

title: Give leftover cents to the first payers
branch: fix/12-split-cents
base: main
state: ready
opened: 2026-12-09

## Description

Fixes issue 12. `split_even` now hands the leftover cents to the first payers, so the shares
add up to the total. `./ci.sh` passes.
