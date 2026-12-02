---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Method, identifiers and upper-ontology position

## Context

Three things must be fixed before the first term is written: how we work, how things are named, and where we stand on upper ontologies. Evidence: [dossier 01](../research/01-ontology-engineering.md).

## Decision

### A. Method

LOT is the reference methodology. From day one:

1. Written purpose, scope and prioritised competency questions.
2. One line of rationale per question and per decision.
3. Each question as a query with sample data and expected result, re-run on every change.
4. SKOS hierarchy, thin OWL schema kept separate, SHACL for data.
5. Reuse terms, not whole imports.
6. Label and definition on every term; licence, creators and version on the ontology.
7. Git, semantic versioning, changelog.
8. Mappings as SKOS matches, with justification, in SSSOM.
9. Pitfall scan on the OWL layer.
10. Domain-expert review of each cycle.

Postponed until the first public release: content negotiation, generated HTML documentation, registry listings.

### B. Identifiers

| | Namespace | Prefix |
|---|---|---|
| Core terms | `https://w3id.org/v-edu/core/` | `v-edu:` |
| Brazil items | `https://w3id.org/v-edu/br/` | `v-edu-br:` |

Later modules and countries are siblings: `…/v-edu/<module>/`, `…/v-edu/<country>/`, with the ISO 3166-1 alpha-2 country code in lower case.

1. **Term IRIs** (classes, properties): readable English names, never renamed after release.
2. **Data-item IRIs** (objectives, competences, topics): a UUID. Never the official code.
3. **The official code** is a `skos:notation`.
4. **Slash namespaces** throughout.
5. **No edition, year, version or organisation name** in any IRI. The edition is a property of the item.
6. **Versioning:** the ontology and each country data set are versioned as a whole, with semantic versioning.
7. **Change:** a change of meaning mints a new IRI; an editorial fix keeps it. Nothing released is deleted.
8. **Deprecation:** deprecated items are flagged and point to their replacement.
9. **Language** is a tag on the text, never part of the IRI. Brazilian content uses `pt-BR`, so European Portuguese can be added beside it.
10. **Resolver:** w3id.org, registered at the first public release, with two maintainers. Each release is archived with a DOI.

`v-edu` was free at w3id.org on 2026-12-01. That is not a reservation.

### C. Upper ontology

**Postponed, with safeguards.** No upper ontology is adopted or imported.

Safeguards in the core:

1. A statement is not the thing it describes. A learning objective is normative text; the capacity it describes belongs to a person. One IRI never stands for both.
2. A required type and a personal instance are different entities.
3. SKOS concepts stay individuals. No concept is also a class.
4. `skos:broader` is not overloaded: part-of-framework, specialisation and grouping are distinct relations.
5. Minimal OWL axioms: no disjointness or global domain and range that prejudge what kind of thing a class is.
6. Any future alignment lives in a separate, non-normative file that imports the core.
7. Each core class has one plain line saying what kind of thing it is: text, role, capacity, process or grouping.

Reopen when:

- ISO/IEC 21838-5 (UFO) is published;
- work starts on the legislation or accessibility module;
- a partner, funder or regulator requires a named upper ontology.

## Consequences

- Good: published IRIs survive new curriculum editions and new countries.
- Good: the choice of upper ontology stays open at low cost.
- Bad: UUIDs are not readable; finding an item by its official code needs an index.
- Bad: an alignment made later is harder than starting from an upper ontology. The safeguards reduce that cost; they do not remove it.

## Confirmation

- No data-item IRI contains an official code, a year or a version.
- No core file imports an upper ontology.
- Every core class has its one-line kind statement.
- Every competency question has a query and an expected result.
