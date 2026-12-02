---
status: accepted
date: 2026-12-02
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Groupings and content topics of a derived framework

## Context

[ADR-0009](0009-items-of-derived-frameworks.md) gave every objective of a derived framework its own identity. It left the groupings and content topics open. The tables of the Currículo Paulista (Educação Infantil and Ensino Fundamental) were then read cell by cell.

What the reading showed:

- The tables use the organisers of the BNCC: fields of experience, thematic units, axes, fields of activity, language practices and knowledge objects.
- 101 of the 121 groupings and 496 of the 798 knowledge objects print the name of one of the BNCC, in the same subject. The others are new or reworded.
- The document prints the same name in several forms (case, spacing, a missing accent).
- A few cells name two groupings, one under the other.

## Decision

1. **Groupings and content topics of a derived framework are its own items**, as its objectives are. They are not shared with the original framework.
2. **Their link to the original is `v-edu:basedOn`**, with no finer relation. It is stated when the two names are equal after removing case, accents, spacing and punctuation, in the same subject and, for groupings, of the same type. This is a rule, not a judgement, so the link carries no review stage.
3. **A name printed in several forms is one item.** The most frequent form is the `skos:prefLabel`; the others are `skos:altLabel`.
4. **A cell that names two groupings is divided only when both names are also printed alone.** Otherwise it is kept whole.
5. **Grouping types are shared within a country**, as levels, subjects and denominations are.

## Consequences

- Good: "which topics did the state add" has an exact answer.
- Good: a query by grouping or topic works inside one framework without reading the other.
- Bad: a reworded name gets no link, even when a reader would see the same topic. Linking those is curation, for later.
- Bad: singular and plural forms of a name stay two items until someone reviews them.

## Confirmation

- Every objective of Ensino Fundamental of the Currículo Paulista is in at least one grouping and addresses at least one knowledge object; every objective of Educação Infantil is in its field of experience.
- The counts of groupings and topics with no counterpart are a test.
