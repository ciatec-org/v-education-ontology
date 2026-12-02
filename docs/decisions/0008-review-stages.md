---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Review stages for mappings and curation

## Context

Mappings to external vocabularies and curation statements depend on a specialist's judgement. [ADR-0003](0003-curriculum-core.md) requires that what is added on top of the norm be marked. Readers need to know where each item stands in the review, and nothing else.

## Decision

Three stages, as a vocabulary of the core (`ontology/core/review-stages.ttl`):

| Stage | Meaning |
|---|---|
| `awaiting-review` | Written and checked against the sources. A specialist has yet to review it. |
| `in-review` | A specialist is reviewing it. |
| `validated` | Reviewed and accepted by a named specialist. |

1. Every mapping and every curation statement carries one stage (`v-edu:reviewStage`; in SSSOM files, the column `ext_review_stage`).
2. A `validated` item names who validated it.
3. The stage says where the item stands. It does not say how the item was produced.
4. The norm carries no stage: it is the official text, and its check is the comparison with the source.

## Consequences

- Good: a reader sees at a glance what a specialist has already accepted.
- Good: review can proceed item by item.
- Bad: one more field to keep up to date.

## Confirmation

- The mapping check rejects a row with no stage, with an unknown stage, or `validated` with no reviewer.
