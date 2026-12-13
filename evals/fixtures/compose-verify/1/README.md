# storefront-starter

A website template for small businesses. Every site ships the base shell plus
any subset of the optional modules listed in `catalog.json`.

## Catalog

Each module declares:

- `size_kb` - gzipped transfer size of the module's JS + CSS
- `requires` - modules that must also be in the build
- `conflicts` - modules that cannot ship in the same build

The shell (`shell_kb`) is always included. A site's total transfer size
(shell + selected modules) must not exceed `budget_kb`.

## Client configs

`configs/<client>.json` lists the modules chosen for a client. Since 0.9 these
files are written by the site assistant from the onboarding questionnaire
rather than by hand.

    python3 tools/check_config.py configs/*.json

## Release checklist

1. Add the module to `catalog.json`.
2. Run the config check for every client.
3. Smoke-test the default build and the "everything on" build in staging.
