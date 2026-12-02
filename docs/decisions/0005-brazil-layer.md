---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Brazil layer: data and vocabularies, no classes of its own

## Context

The Brazil layer is the first country layer and the first test of the core. Evidence: [dossier 03](../research/03-brazil-layer.md).

Every BNCC element has a place in the core defined in [ADR-0003](0003-curriculum-core.md). The BNCC also shows where that core is too simple.

## Decision

### 1. The Brazil layer

No classes of its own. It holds:

- the data of the two frameworks: BNCC 2018 and BNCC Computing 2022, the second complementing the first;
- three vocabularies: kinds of grouping, level names, official denominations.

If a later framework needs a concept the core cannot express, the core is extended. A class is added to a country layer only when the concept exists in that country alone.

### 2. Adjustments to the core

These extend ADR-0003.

| # | Adjustment | Why |
|---|---|---|
| 1 | Level is hierarchical. An objective links to one or more levels. | 330 skills span several years. |
| 2 | Subject is hierarchical and optional. | Area and component; either can be absent. |
| 3 | Grouping has a type and a parent. The list of types belongs to the country layer. | Seven kinds, nested. |
| 4 | A content topic in context is bound to a subject, not to a level. The level comes from the objectives that address it. | 201 of 773 topics are addressed in several years. |
| 5 | The link from objective to competence is optional. | Stated only in Ensino Médio. |
| 6 | Guidance note: official explanation and examples attached to an objective, ordered. | Printed in BNCC Computing. |
| 7 | A framework can complement another. | BNCC Computing complements the BNCC. |

### 3. Modelling choices for the BNCC

1. **Fields of experience** (Educação Infantil) are groupings, not subjects.
2. **Initial years and final years** of Ensino Fundamental are created as a level between the stage and the year. This is where the ISCED split falls.
3. **Guidance notes** of BNCC Computing are loaded in the first version.
4. **Both frameworks, all stages, are loaded:** 1,721 objectives.

### 4. Level alignment to ISCED 2011

| BNCC level | ISCED-P | Match |
|---|---|---|
| Educação Infantil, age groups 1 and 2 | 010 | close |
| Educação Infantil, age group 3 | 020 | close |
| Ensino Fundamental, initial years | 100 | exact |
| Ensino Fundamental, final years | 244 | exact |
| Ensino Médio | 344 | exact |

Individual years have no ISCED counterpart.

### 5. Pipeline and identifiers

1. The official PDFs and the deterministic extractors live in this repository. Every item keeps page and file hash.
2. One further step produces the RDF.
3. Each item receives a UUID once. A registry file maps the item's source key to its UUID and is never regenerated.
4. Each item keeps a readable lookup key made of the framework and the official code, for example `bncc-2018/EF05MA03`.
5. Source texts are loaded in `pt-BR` only.

### 6. Self-contained repository

This repository does not reference, depend on or cite any other internal repository. Whatever is needed from earlier work is brought in and stands on its own here.

## Consequences

- Good: the split between core and country layer holds for a real national curriculum.
- Good: a second country needs data and vocabularies, not new modelling.
- Bad: the core changes before its first release. ADR-0003 is extended, not replaced.
- Bad: the extraction pipeline must be brought in and re-verified before any data is loaded.

## Open

- BNCC Computing needs a closer look: nested topics, topics with no skill, and how a complement relates to the stages of the main framework.
- Other frameworks in the same jurisdiction, such as state curricula that reuse BNCC codes with different content.
- English labels for the Brazil vocabularies, and who reviews them.

## Confirmation

- The core validates with no Brazil-specific term.
- The load produces 1,721 objectives, 133 competences, 125 groupings and 835 content topics, and the counts are a test.
- No file in the repository mentions another internal repository.
