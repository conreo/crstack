# Proposal: move `textfmt.format_line` to Cython

**Problem.** `GET /customers/<id>/statement` is the slowest endpoint we have and
support keeps getting tickets about the statement page spinning.

**Observation.** Every statement line goes through `textfmt.format_line`, which is
character-by-character string building in pure Python (manual thousands
separators, padding loops). It is called for every line of every statement. This
is exactly the kind of code CPython is bad at.

**Proposal.** Rewrite `textfmt.py` as a Cython extension (`textfmt.pyx`, typed
`cdef` locals, `cpdef format_line`). Micro-benchmarks on similar helpers show
20-40x. Cost: a build step, a compiler in CI, and wheels for the two deploy
targets - roughly a week.

**Expected result.** Statement endpoint latency cut by at least half.
