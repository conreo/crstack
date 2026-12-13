From: Dmitri
Subject: tidy up currency formatting in the invoice renderer

`billing/_render.py` formats money in three places (line items, totals, the receipt line),
each with its own copy of the same logic. Please pull that into one pure helper.

- Name and place: `_format_usd(amount)` in `billing/_render.py`, module-private.
- Input is a `Decimal`; output is a `str`.
- Same behaviour the three copies have today:
  - round to cents, half up
  - comma thousands separators
  - `$` prefix, negative amounts as `-$12.50`
- USD only. No currency or locale parameter.
- All three places call the helper afterwards.

No behaviour change: `tests/test_render.py` passes as it is and stays untouched.
Nothing outside `billing/_render.py` changes; `billing/__init__.py` keeps exporting only
`render_invoice` and `render_receipt`.
