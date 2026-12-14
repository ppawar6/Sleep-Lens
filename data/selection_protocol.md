# Corpus and information-unit protocol

## Inclusion

Include a public paper or abstract about adults (18+ or an explicitly older-adult cohort) in which exercise or physical-activity exposure is compared with a control/comparator or baseline and at least one sleep outcome is reported. The source must have a stable URL and a recorded PMID or DOI when available. Eligibility and reuse permission are recorded separately.

## Exclusion

Exclude pediatric-only samples, animal or mechanistic-only studies, protocols without sleep results, editorials/reviews without an original exercise comparison, records with no stable public source, and records whose reuse status cannot be determined for the planned stored text. Do not infer eligibility from a title alone.

## Unit selection

Select atomic units from the source before reading the saved summary. Each unit gets a stable ID, source evidence span, semantic type, and rationale. The minimum coverage frame is: population; design; exercise intervention and comparator; sleep outcome and time point; reported effect and uncertainty; and interpretation-changing qualifications (duration, follow-up, limitations, null results, or population restrictions). A unit is consequential when losing it could change interpretation of who was studied, what was compared, when/how measured, the direction/size/uncertainty of the result, or an important qualification. Shorter wording that preserves that meaning is reasonable compression.

The manifest has **15 eligible records with usable public abstract or publisher Summary text**, including P08's publisher Summary. Eligibility and reuse status are separate: restricted or unclear text remains in `data/local_inputs/` and is not redistributed. Shared-cohort checks are recorded in the manifest; similar author groups are not treated as shared cohorts without source evidence. The saved summaries use prompt SLEEP-LENS-S1 v2. A source detail is consequential when losing it could change interpretation of the population, comparator, outcome/time point, effect or uncertainty, or a material qualification. Shortening a detail is reasonable compression when the interpretation remains unchanged.
