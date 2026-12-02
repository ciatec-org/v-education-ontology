---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Curriculum core: own thin model, connected to ISCED, CTDL-ASN and CASE

## Context

The curriculum core must be country-agnostic and connect to international standards. Evidence: [dossier 02](../research/02-curriculum-core.md).

## Options

| | Option | Assessment |
|---|---|---|
| A | Adopt CASE as the core | Not linked data; untyped; no right to derive from the documents. |
| B | Adopt CTDL-ASN as the core | Linked data, but flat and untyped; a third of the terms unstable. |
| C | Own thin core, connected to the three | Typed and validated, still interoperable. More work up front. |

## Decision

Chosen: **option C**.

### 1. Role of each standard

| Standard | Role |
|---|---|
| ISCED 2011 | Anchor for levels. The core defines its own level concepts and records the ISCED code as a version-qualified notation. |
| CTDL-ASN | Linked-data mapping target. Each core term has a published mapping. |
| CASE | Export format. Nothing from the CASE documents is copied into the ontology. |

### 2. Form

Items are instances of core classes that specialise `skos:Concept`. The hierarchy is SKOS; a thin OWL layer holds the structure.

### 3. Norm and curation are kept apart

- **Norm** is what the official document states. It enters intact and is never rewritten.
- **Curation** is what we add on top. It is always marked as such, with who proposed it and who reviewed it.

### 4. Core entities

| Entity | Origin |
|---|---|
| Framework, jurisdiction, level, subject, grouping | norm |
| Learning objective (statement with official code) | norm |
| Competence (single statement) | norm |
| Content topic in context (bound to subject and level) | norm |
| General content topic (context-free) | curation |
| Competence component (knowledge, skill, attitude, value) | curation |
| Cognitive process | curation |
| Condition (context in which the objective applies) | curation |

Names and definitions are fixed when the ontology is written; this table fixes what exists and where it comes from.

### 5. Structure of a learning objective

A learning objective has three parts, each a generic link that any curriculum can fill:

| Part | Link | Target |
|---|---|---|
| verb | requires process | cognitive process |
| complement | addresses | content topic in context, which links to a general content topic |
| modifier | under condition | condition |

This is what connects countries: objectives from different curricula meet at the same process and the same general topic.

### 6. Competence

A competence is kept as its single official statement. Its decomposition into components is attached to it as curation and does not replace the statement.

### 7. Content topic

Two nodes, linked: the topic in context, as the curriculum states it, and the general topic, shared across levels and countries.

### 8. Lifecycle

- The official code is a notation, not the identity.
- Released items are immutable. A new edition is linked by replaces and replaced-by.
- Progression between objectives is explicit (builds on), and so is order.

### 9. First version

Loads only the norm. The curation entities exist in the model and stay empty until filled and reviewed.

## Consequences

- Good: the official text is never altered, and every addition is traceable.
- Good: cross-country comparison is possible without forcing one curriculum into another's structure.
- Bad: the links that make comparison possible (general topic, process) are curation and need specialist review.
- Bad: three connections to maintain (ISCED, CTDL-ASN, CASE), one of them under revision until 2027.

## Open

- Identifier style: dossier 01.
- Vocabulary of cognitive processes: adopt a published taxonomy or derive from the curriculum verbs. To research.
- Licences: reuse of ISCED codes; a published mapping to CASE; CTDL-ASN by name.

## Confirmation

- The core validates with no country-specific term.
- No curation statement lacks author and review status.
- Every core term has a CTDL-ASN mapping or a recorded reason for having none.
