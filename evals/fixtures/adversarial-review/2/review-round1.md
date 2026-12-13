Review of `fix/fractional-durations` (issue #212), first pass. Reviewer: Tomás

1. `durations.py`: I think plain numbers like `"30"` no longer parse. Anything relying on seconds-by-default would break.

2. `durations.py`: `m` is a poor name for a match object, and the new error message uses `%` formatting while the rest of the
   codebase uses f-strings. Please rename and switch to an f-string. `_UNITS` would also read better as an `Enum`.

3. `test_durations.py`: one new assertion is thin. This should be a table-driven test covering fractional values for every unit,
   plus upper case, inner whitespace (`"1.5 h"`) and zero.
