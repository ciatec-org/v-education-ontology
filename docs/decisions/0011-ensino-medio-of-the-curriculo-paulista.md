---
status: accepted
date: 2026-12-02
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# The Ensino Médio volume of the Currículo Paulista

## Context

The Currículo Paulista is two official documents: Educação Infantil and Ensino Fundamental (2019) and Ensino Médio (2020). The second was read in full after [ADR-0009](0009-items-of-derived-frameworks.md) and [ADR-0010](0010-groupings-and-topics-of-derived-frameworks.md).

What the reading showed:

- 193 skills. Every one of the 183 of the BNCC for the stage is reached; 174 keep code and text, 3 keep the code and reword, 16 are parts of 6 BNCC skills.
- The 21 specific competences print the text of the BNCC.
- Each skill is printed beside its competence. 22 skills of Língua Portuguesa appear under more than one.
- The volume adds what the BNCC does not state for the stage: 643 knowledge objects, each under a curriculum component (Biologia, Física, Química, Filosofia, Sociologia among them); thematic units for Ciências da Natureza; and "categories" for Ciências Humanas.

## Decision

1. **The volume is a framework of its own**, `curriculo-paulista-em-2020`, derived from the BNCC and complementing `curriculo-paulista-2019`. Two documents published in two years are two frameworks.
2. **Its competences are its own items**, linked to the competence of the BNCC with the same number in the same area by `v-edu:restates` or `v-edu:adapts`, as objectives are.
3. **A skill printed under several competences is one item** that develops each of them.
4. **A state layer may add subjects and grouping types** its documents name and the country layer lacks. They live in the vocabulary of the state layer and hang from the areas of the country layer. This refines item 5 of ADR-0009 and of ADR-0010.
5. **A knowledge object belongs to every component named above it** in its cell; with none named, to the area.

## Consequences

- Good: the stage where the BNCC states no content now has content topics, by component.
- Good: questions per framework need no special case for the second volume.
- Bad: the five subjects added for São Paulo are taught in the whole country; another state layer would repeat them until they are promoted to the country layer.

## Confirmation

- Every skill of the BNCC for Ensino Médio is reached by a skill of the volume.
- Every skill of the volume develops at least one competence and addresses at least one knowledge object.
- The counts of each relation are a test.
