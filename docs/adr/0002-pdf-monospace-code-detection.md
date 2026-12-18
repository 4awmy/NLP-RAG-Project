# ADR 0002: Monospace-font detection for PDF code

- **Status:** Accepted
- **Decision owners:** Knowledge-base ingestion stage 2.1

## Context

Book PDFs mix prose and C++ examples on the same pages. A reliable parser must
identify code while preserving line breaks and indentation. Regex-only rules
depend on code vocabulary and punctuation, while a layout model adds a large
runtime dependency and requires training or model selection.

## Decision

Use `pdfplumber` character data and classify a line as code when more than 70%
of its characters use a recognized monospace font. Consecutive code lines are
wrapped in `cpp` fences, with indentation reconstructed from character
positions and the median monospace glyph width. Font-name matching includes
common typewriter families such as `Tt-Kp` and `LMMono`.

## Consequences

- Code detection is deterministic and does not add a model dependency.
- New PDF font families may require an explicit marker and a fixture check.
- Font-based detection can miss code rendered in a proportional font or
  misclassify monospace tables; sampled PDF output must be checked manually.
- Regex remains useful for text cleanup, but does not decide whether a line is
  code.
