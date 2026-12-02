---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Licence: CC BY 4.0

## Context

The ontology is meant to become a reference that others adopt, and it is also meant to be used commercially by its owner. A licence must be declared before any release ([ADR-0004](0004-method-identifiers-upper-ontology.md)).

## Options

| | Option | Assessment |
|---|---|---|
| A | Non-commercial licence for everything | Others cannot use it in products, so it does not become a reference. Ontology assessment criteria expect an open licence. A non-commercial licence was noted as something to avoid in a published national curriculum [dossier 02](../research/02-curriculum-core.md). |
| B | Open licence for everything | Maximises adoption. The owner keeps every right, including commercial use. |
| C | Open for the core, restricted for curation data | Protects the original work, at the cost of two regimes. |

## Decision

Chosen: **option B, Creative Commons Attribution 4.0 International (CC BY 4.0)**. It is the licence recommended for vocabularies in the guidance adopted here ([dossier 01](../research/01-ontology-engineering.md)).

1. It covers what is authored in this repository: the ontology, the vocabularies, the data produced from official documents, the documentation and the tools.
2. It does not cover third-party material. Each folder of `sources/` and `benchmarks/` states the licence of what it holds.
3. Official curriculum texts loaded as data remain what they are: public official texts. The licence covers their structuring, not the texts.
4. Curation data does not exist yet. When it does, its licence can be decided separately, in a new ADR.

## Consequences

- Good: anyone can adopt the ontology, including in products, with attribution.
- Good: meets the open-licence expectation of ontology registries and assessment tools.
- Bad: competitors can use it too. The advantage must come from curation, data and products, not from the vocabulary.

## Confirmation

- `LICENSE` holds the official text of CC BY 4.0.
- The ontology declares `dcterms:license`.
