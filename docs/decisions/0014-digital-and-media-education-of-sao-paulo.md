---
status: accepted
date: 2026-12-02
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# The digital and media education complement of the Currículo Paulista

## Context

In 2025 São Paulo published "Educação Digital e Midiática: complemento ao Currículo Paulista" (ISBN 978-65-89101-04-8; file corrected on 27 January 2026). It was read in full.

What the reading showed:

- It prints the 141 skills of the BNCC Computação under the same codes, for the three stages: 136 with the same text, 5 reworded. One code is printed with a digit too many and one without its opening parenthesis.
- It keeps the organisers of the BNCC Computação: three axes, the broad statements of the Anos Finais, knowledge objects and their sub-topics, and the seven competences of Ensino Médio, three of them reworded.
- It adds, for each skill, descriptors or an explanation, and examples.
- In the Anos Iniciais it lists, beside each skill, codes of skills of the first volume of the Currículo Paulista to work together with it: 354 codes, 12 of which name no skill of that volume as printed.

## Decision

1. **The complement is a framework of the São Paulo layer**, `curriculo-paulista-digital-2025`, derived from the BNCC Computação and complementing the first volume. Its items are its own, linked as [ADR-0009](0009-items-of-derived-frameworks.md), [ADR-0010](0010-groupings-and-topics-of-derived-frameworks.md) and [ADR-0011](0011-ensino-medio-of-the-curriculo-paulista.md) decide.
2. **A competence printed with no number is the one its skills develop in the original framework.** The codes say which; the texts are then compared.
3. **Descriptors, explanations and examples are a guidance note** of the skill.
4. **A code suggested for transversal work is a `skos:related` link** between the two skills. The document states the pairing and no more than that. A code that names no skill is listed for review and not linked.

## Consequences

- Good: the state layer now covers everything the country layer covers.
- Good: the suggested pairings join Computing to the other components, which the BNCC Computação does not do.
- Bad: `skos:related` is symmetric and says nothing of the kind of relation. A finer property waits for a second document that needs it.
- Bad: the 12 codes with no skill are probably misprints; they stay unlinked until reviewed.

## Confirmation

- Every skill of the BNCC Computação is reached by a skill of the complement.
- Every skill of the complement has guidance.
- The counts of each relation are a test.
