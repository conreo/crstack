# How I invoice today

I am a solo consultant with the same four clients for three years. Everything
lives in one spreadsheet plus an automation I no longer trust:

- `export/clients.csv` and `export/hours.csv` are the two tabs of the sheet,
  exported on 2026-12-03. I log hours through a form that appends to `Hours`.
- `automation/monthly_invoice.json` is the export of the automation that runs
  on the 1st of each month, computes last month's invoices in the "formatter"
  step (spreadsheet formulas) and posts them to a rendering service that sends
  back Markdown and a PDF.
- `export/invoice-2026-10-C2.md` is what it produced for one client in October.
  The clients have been paying invoices in exactly this shape and to the cent.

I pay for three subscriptions to do this, and I want it on my laptop instead:
log hours, see the month, produce the invoices.
