# ADR 0002: Monospace-font detection for PDF code

- **Status:** Accepted
- **Decision owners:** Knowledge-base ingestion stage 2.1

## Context

Book PDFs mix prose and C++ examples on the same pages. A reliable parser must
identify code while preserving line breaks and indentation. Regex-only rules
depend on code vocabulary and punctuation, while a layout model adds a large
runtime dependency and requires training or model selection.

## Decision

Use `pdfplumber` character data to identify code-line candidates when more
than 70% of their characters use a recognized monospace font. Fence a
consecutive candidate block as C++ only when it also contains recognizable
C++ syntax; this avoids treating figure labels and value tables as code.
Estimate body font size from non-monospace text, and remove repeated running
headers before rendering. Merge adjacent C++ fences across page breaks when
only whitespace separates them. Reconstruct code indentation from character
positions and the median monospace glyph width. Font-name matching includes
common typewriter families such as `Tt-Kp` and `LMMono`.

## Consequences

- Code detection is deterministic and does not add a model dependency.
- Unmapped math-extension glyphs are mapped when known and otherwise omitted,
  rather than leaking `(cid:NN)` placeholders into documents.
- New PDF font families may require an explicit marker and a fixture check.
- The syntax check can miss code without recognizable C++ tokens, and
  monospace candidates can still include non-code text; sampled PDF output
  must be checked manually.
- Regex remains useful for text cleanup, but does not decide whether a line is
  code.
