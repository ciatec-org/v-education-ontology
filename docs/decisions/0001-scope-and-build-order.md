---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Scope and build order: curriculum core and BNCC first

## Context

Three earlier repositories modelled overlapping parts of the domain and diverged: three models of the BNCC, three namespaces, opposite choices of upper ontology. The domain has many layers (curriculum, accessibility, legislation, content, assessment). Starting all of them at once repeats the problem.

## Decision

1. **One repository**, started from scratch. The earlier ones are input material and stay read-only until migrated.
2. **Agnostic core, country layers.** The core has no country-specific term. Brazil is the first country layer.
3. **Build order:**
   1. ontology engineering practices and upper ontologies, only what is needed to start;
   2. agnostic curriculum core;
   3. Brazil layer with the BNCC;
   4. later: accessibility (Universal Design for Learning as the likely agnostic base);
   5. later: legislation.
4. **International anchors.** ISCED, CASE and CTDL-ASN are examined before any curriculum term is defined, because the ontology is expected to connect to them.
5. **Two constraints on the first version**, so later modules fit without rework:
   - stable identifiers for every curriculum item;
   - nothing about accessibility or legislation inside the curriculum core.
6. **One exception:** the acts that establish the BNCC enter as the source of the curriculum, without a legislation module.

## Consequences

- Good: one deliverable at a time, each testable.
- Good: later modules attach to stable identifiers.
- Bad: questions that cross curriculum and accessibility cannot be answered in the first version.

## Confirmation

- The curriculum core validates with no term from a country layer.
- The full BNCC loads into the Brazil layer.
