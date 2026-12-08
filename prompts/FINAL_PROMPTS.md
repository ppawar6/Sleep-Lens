# Final prompt appendix

## Structured source extraction (SLEEP-LENS-E1 v1)

Given the complete public source text, extract atomic information units before seeing any generated summary. For each unit return `unit_id`, `semantic_type`, a verbatim evidence span, normalized unit text, and a one-sentence inclusion rationale. Cover population, design, intervention, comparator, sleep outcome, time point, effect and uncertainty, and interpretation-changing qualifications. Do not decide whether a summary preserves a unit.

## Structured summary extraction (SLEEP-LENS-E2 v1)

Given only the saved summary, extract typed entities, claims, evidence spans, relations, and uncertainty/qualification language from that summary. Do not import source units, labels, or omission decisions. Return an empty result when the summary does not state a concept.

## Summary generation (SLEEP-LENS-S1 v2)

Using the supplied source text, produce a concise structured summary for a research reader. Preserve population, design, comparator, exercise dose, sleep outcome/time point, effect direction and uncertainty when reported, and qualifications that materially affect interpretation. Do not add unsupported claims. Save the exact source input, prompt ID/version, settings, model identifier when exposed, and output.

## Required disclosure

The repository uses AI assistance for code and pilot summaries. Model version and settings are recorded as unavailable when not exposed; they are never fabricated. Human agreement and final metrics are produced only from two completed independent worksheets.
