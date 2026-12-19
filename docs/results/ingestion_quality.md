# Ingestion quality

## Corpus snapshot

Generated with `python scripts/ingest_report.py`. Page totals are physical PDF
pages; the number in parentheses is the count retained after `skip_pages`.

| Source | Pages | Documents | Characters | C++ code blocks |
|---|---:|---:|---:|---:|
| CPH | 296 (280 kept) | 67 | 395,484 | 199 |
| ODS | 336 (312 kept) | 17 | 436,008 | 195 |
| A³C⁵ | 842 (830 kept) | 9 | 1,821,719 | 1,264 |
| cp-algorithms | — | 164 | 1,627,956 | 239 |
| C++ Core Guidelines | — | 478 | 750,698 | 0 |

## Code extraction spot check

Five sampled pages per PDF were checked against their extracted PDF characters
and glyph positions. The largest detected code block on each sampled page was
used for line comparison.

| Source | Sampled pages | Lines compared | Text lines matched | Indentation positions matched |
|---|---|---:|---:|---:|
| ODS | 107, 229, 231, 263, 301 | 52 | 52/52 | 52/52 |
| A³C⁵ | 21, 188, 240, 337, 738 | 246 | 246/246 | 246/246 |
| CPH | 17, 39, 52, 209, 213 | 28 | 28/28 | 28/28 |

This is a small sample, not a corpus-wide precision guarantee. It validates
the sampled text and indentation reconstruction against PDF character
coordinates; new source PDFs or font families still need their own checks.
