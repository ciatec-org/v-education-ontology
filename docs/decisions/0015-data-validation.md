---
status: accepted
date: 2026-12-02
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Validation of the data with SHACL

## Context

The competency questions check that the graph answers chosen cases correctly. They do not check every item. Seven frameworks were loaded with no rule saying what each item must carry. [ADR-0004](0004-method-identifiers-upper-ontology.md) chose SHACL for this and left it to be written.

## Decision

1. **One file of shapes per layer**, mirroring the ontology: `shapes/core.ttl`, `shapes/br.ttl`, `shapes/br-sp.ttl`. A layer is validated with its own shapes and those of the layers above it.
2. **Two severities.** A violation breaks the model: an item with no text, no framework or no source; a link to a thing of the wrong kind; a code out of its form. A warning marks what official documents do leave out: an objective nothing organises, a framework with no act recorded.
3. **Every shape names the decision records it enforces.** A rule with no decision behind it does not enter.
4. **The model is not closed.** A shape requires what is mandatory and forbids nothing else, so a new layer can add properties.
5. **An exception is written as a rule.** A rule on codes holds for the frameworks that have codes; the parameters of 2025, which have none, are not an offence.
6. **`tools/validate.py` runs it all and fails on any violation.** The property rules go through a SHACL engine. The SPARQL rules are run once for all the items a shape targets, not once per item as an engine does: same rule, same result, minutes saved.

## Consequences

- Good: every item is checked, not a sample.
- Good: the first run found a real defect: 960 groupings and content topics of the BNCC named no source document. It is fixed.
- Bad: a run takes about seven minutes on the whole graph.
- Bad: the SPARQL rules depend on the runner of this repository to be fast; a standard engine applies them correctly but slowly.

## Confirmation

- `python -P tools/validate.py` reports no violation.
- The warnings it reports are each known and listed in the README.
