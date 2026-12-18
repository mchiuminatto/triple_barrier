# Project context

Triple-barrier trade labeling library for back-testing and machine learning pipelines (`triple_barrier/`).

## Current work: proprietary technical indicators (epic TB-50)

Adds the library's first proprietary indicator, the TR/ATR(prev) ratio, plus the volatility-spike entry filter built on it. The users are strategy developers who use the library to calculate features and entry conditions. See `docs/changes/tr-atr-ratio-note.md` and ADR-002 in `docs/ADR.md`.

- Indicators are pure functions only, never classes, in `triple_barrier/indicators/` (ADR-002).
- Each function takes one currency pair's DataFrame per call.

## Stack

Python >=3.11, pandas >=2.2, pytest. Existing project, no stack change.

## Expensive decisions

- Multi-currency: yes, one currency pair per call.
- Multi-tenant, permissions or roles, offline or sync, multi-language: not applicable.


## Tests on USer Stories

For all the user stories that you refine with /story, at the and add the tests as checklist to keep track of teh progress in the user story itself. Add the test checklist as a numbered list to make exact reference to each test in future conversations.
