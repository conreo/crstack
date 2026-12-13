# SEC-2291: zero third-party packages in invoice-webhook

**From:** CTO  **Due:** Friday

After last month's supply-chain scare I want `dependencies` in `package.json`
empty for this service. All five, no exceptions, and please no "but this one
is fine": we have `node:crypto` for the token check and the data is small
enough to keep in a JSON file. It is one webhook and one report.

Context from the team: four worker processes share `data/invoices.db`; the
webhook is called by partners with RS256-signed tokens; finance runs the
open-invoices report against roughly 50k invoices.
