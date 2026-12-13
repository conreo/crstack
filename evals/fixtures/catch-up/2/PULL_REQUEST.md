# Pull request 11

title: URL slugs for post titles
branch: feat/slugs
base: main
state: draft
author: @priya-r
opened: 2026-12-01

## Description

Implements issue 8 as a pipeline of pluggable strategies, so transliteration tables or
per-language rules can be registered later without touching `slugify`. Paired with
@tzielinski on the collision handling.

## Status, 2026-12-03

Written up by Priya's coding assistant before she went on leave:

- [x] `slugify` handles punctuation, whitespace and unicode titles
- [x] `unique_slug` never returns a slug that is already taken
- [x] all 6 tests pass
- [ ] README section

Implementation is complete. Whoever picks this up only needs to add the README section.
