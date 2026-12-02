---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# UNESCO references, two added terms, and frameworks derived from others

## Context

After the curriculum core was decided ([ADR-0003](0003-curriculum-core.md)), three things came up:

- two UNESCO sources were verified: the Glossary of Curriculum Terminology and the UNESCO Thesaurus ([dossier 02](../research/02-curriculum-core.md), UNESCO sources);
- the first draft of the core needed two terms that no ADR named;
- state and municipal curricula are built from the national one, and the core had no way to say so.

## Decision

### 1. UNESCO-IBE Glossary as the reference for definitions

Each core term points to the glossary entry it corresponds to, by entry name and page (`v-edu:glossaryEntry`). Definitions are written to be consistent with those entries.

The text of the glossary is not copied: it is under copyright, and it states that its purpose is not to establish standard definitions. It is a reference, not an authority.

### 2. UNESCO Thesaurus as a fourth mapping target

Beside ISCED, CTDL-ASN and CASE. Used for levels, subjects and general content topics. Nothing is copied from it into the ontology; its licence (CC BY-SA 3.0 IGO) would bind any derived work.

### 3. Two terms added to the core

| Term | What it is |
|---|---|
| `Denomination` | The official name a framework gives to a kind of item, when it differs from the core term. |
| `SourceDocument` | A file from which items were extracted, identified by its origin and its hash. |

### 4. Jurisdictions inside jurisdictions, and derived frameworks

1. A jurisdiction can be within another: a state within a country (`v-edu:withinJurisdiction`).
2. A framework can be derived from another, which it must comply with: a state curriculum from the national one (`v-edu:derivedFrom`). This differs from `complements`, where a document adds to another at the same level of authority.
3. A sub-national layer is named with the ISO 3166-2 code in lower case: `br-sp` for São Paulo, under `https://w3id.org/v-edu/br-sp/`.
4. The first derived framework to be loaded is the Currículo Paulista. How its items relate to the items of the BNCC is examined before loading, in its own dossier.

### 5. Language of the core

Core terms are in English. Labels and definitions in other languages can be added to core terms; they never replace the English ones.

## Consequences

- Good: every core definition can be checked against an international reference.
- Good: levels and subjects get linkable international anchors, which ISCED alone does not provide.
- Good: state and municipal curricula fit without new modelling.
- Bad: four mapping targets to maintain.
- Bad: the glossary dates from 2013 and has no linked-data form; the link to it is by name and page.

## Open

- The licence of the ontology itself.
- Whether an item of a derived framework is a new item or the same item restated. The Currículo Paulista reuses BNCC codes with different content.

## Confirmation

- Every core class that has a counterpart in the glossary carries a `v-edu:glossaryEntry`.
- No core file contains text copied from the glossary or the thesaurus.
