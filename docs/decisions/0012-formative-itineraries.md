---
status: accepted
date: 2026-12-02
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Skills of the formative itineraries of Ensino Médio

## Context

Besides the general education of the BNCC, Ensino Médio has formative itineraries. Their skills are not in the BNCC: Portaria MEC nº 1.432/2018 states them [@mec2018itinerarios], and the Currículo Paulista prints them, naming the act as its source (PDF pages 197 and 200 of its Ensino Médio volume).

What the reading of the two documents showed:

- The act states 72 skills in two tables: 12 "associated with the general competences of the BNCC" and 12 for each of the four areas and for technical and professional education. Every skill is under one of four structuring axes.
- The act relates the 12 skills of the first table to the general competences as a whole. It pairs no skill with a competence.
- The Currículo Paulista prints the 72 skills under the same codes: 69 with the same text, 3 reworded.

## Decision

1. **The annex of the act is a framework of the Brazil layer**, `referenciais-itinerarios-2018`, established by the act and complementing the BNCC. Its codes have their own datatype, `br:itineraryCode`.
2. **Its link to the BNCC is the one between the two frameworks.** No skill is linked to a general competence, because the act does not say which. Pairing them is curation, for later.
3. **Its groupings are the four structuring axes and the five itineraries** (the four areas and technical and professional education). Two grouping types are added to the Brazil layer.
4. **The skills printed by the Currículo Paulista are items of its Ensino Médio framework**, linked to the skill of the same code by `v-edu:restates` or `v-edu:adapts` ([ADR-0009](0009-items-of-derived-frameworks.md)). That framework is thus derived from two: the BNCC and this one.

## Consequences

- Good: what the state prescribes for Ensino Médio is in the graph, each part traced to its national origin.
- Good: another state layer links its itinerary skills to the same national items.
- Bad: the file of the act comes from a copy, not from the gazette site, which refuses automated download. The gazette pages inside it are signed; the file is to be replaced by one downloaded from the gazette.
- Bad: the itineraries of the Currículo Paulista themselves (which skills each one combines, and its methodological premises) are not loaded.

## Confirmation

- 72 skills in the act, 12 per scope and 18 per axis; the extractor stops otherwise.
- Every skill of the act is reached by one of the Currículo Paulista.
- The counts of each relation are a test.
