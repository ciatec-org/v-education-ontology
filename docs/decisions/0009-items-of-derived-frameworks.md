---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Items of a derived framework: own identity, linked to the item they come from

## Context

[ADR-0006](0006-unesco-references-and-derived-frameworks.md) lets a framework be derived from another and left open how their items relate. The Currículo Paulista was then read in full and linked to the BNCC.

What the reading showed, for Educação Infantil and Ensino Fundamental:

- The Currículo Paulista has 1,954 objectives; the BNCC has 1,397 for the same stages.
- 29% of the objectives of São Paulo print the same text as the BNCC skill they come from.
- The same code can carry different texts in the two documents.
- The document states how its codes relate to those of the BNCC (PDF pages 29, 30, 159 and 190): the structure is kept; a letter marks an objective unfolded from a BNCC skill; an asterisk marks one created for the state; in Art and Physical Education a skill given for a block of years is unfolded into one per year.

## Decision

1. **Every item of a derived framework is its own item**, with its own identifier, text and source, even when its text is identical to the item it comes from. Two documents by two authorities are two statements.
2. **The link to the original item is one of four relations:**

   | Relation | When |
   |---|---|
   | `v-edu:restates` | same code, same text |
   | `v-edu:adapts` | same code, text changed |
   | `v-edu:unfolds` | one of the parts into which the content of an item of the original was divided (codes ending in A, B, C) |
   | `v-edu:specifiesForLevel` | the version for one level of an item the original gives for several levels (the BNCC's `EF15AR01`, for years 1 to 5, printed as `EF01AR01` for year 1) |

   All four specialise `v-edu:basedOn`, which answers "what does this come from" whatever the kind. An objective that is both a part and a version for one level carries both relations.
3. **The link is norm when the derived document states the rule.** For the Currículo Paulista it does: the target comes from the code, and the choice between `restates` and `adapts` from comparing the two official texts after removing case, spacing and punctuation. No judgement is involved, so these links carry no review stage.
4. **An item with no link was created by the derived framework.** The Currículo Paulista marks such items with an asterisk, which stays in the code.
5. **Levels, subjects and denominations are shared within a country.** A state layer reuses the vocabularies of its country layer.
6. **A state layer is named** with the ISO 3166-2 code in lower case: `br-sp`, namespace `https://w3id.org/v-edu/br-sp/`.

## Consequences

- Good: the question "what did the state change" has an exact answer.
- Good: each framework can be revised without touching the other.
- Good: the rule that the official code is not the identity is confirmed by a real case.
- Bad: texts repeated in both frameworks are stored twice.
- Bad: `adapts` says the text changed, not how much or why. Characterising the change is curation, for later.

## Confirmation

- Every objective of the Currículo Paulista has its own identifier, and points to at most one item of the BNCC.
- The counts of each relation are a test.
- Every skill of the BNCC for the same stages is reached by at least one link, except those the test names.
