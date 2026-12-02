# Competency questions: core

The acceptance tests of the curriculum core, written as templates. A template has parameters in braces and holds for any curriculum.

Each layer applies the templates to real cases in its own language, with the expected answers: [br.md](br.md) for Brazil, [br-sp.md](br-sp.md) for the State of São Paulo.

Each applied question becomes a query with an expected result, re-run on every change ([ADR-0004](../decisions/0004-method-identifiers-upper-ontology.md)).

## Status

| Status | Meaning |
|---|---|
| v1 | Answerable from the norm alone. Must pass in the first version. |
| v1, synthetic | Answerable, but no real data exists yet. Tested with a fabricated example, marked as such. |
| pending | Needs curation. Kept visible so the model keeps a place for it. |

Integrity rules, such as "every objective has a level" or "no code is repeated within a framework", are not competency questions. They are validation shapes.

## A. Find and check an item

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ01 | What is the text of the learning objective with code `{code}`, and which framework does it belong to? | The most basic lookup: the official code leads to the official text. | v1 |
| CQ02 | Which file, page and file hash does item `{item}` come from? | Every item must be traceable to the original document. | v1 |
| CQ03 | In which frameworks does the code `{code}` exist? | A code is unique only within a framework; a missing code returns nothing, not an error. | v1 |

## B. Navigate the structure

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ04 | Which objectives apply to level `{level}` in subject `{subject}`? | The everyday query of a teacher. | v1 |
| CQ05 | Which objectives apply to more than one level? | An objective can span levels. | v1 |
| CQ06 | Which groupings organise subject `{subject}` at level `{level}`, and how do they nest? Per framework. | Groupings have a type and a hierarchy. | v1 |
| CQ07 | Which content topics does subject `{subject}` address, and at which levels does each appear? Per framework. | The level of a topic comes from the objectives that address it. | v1 |
| CQ08 | Which objectives address content topic `{topic}`? | The link between objective and topic, in the other direction. | v1 |

## C. Competences

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ09 | Which competences are scoped to `{scope}`: a framework, an area or a subject? | Competences have a scope. | v1 |
| CQ10 | Which objectives develop competence `{competence}`? | The link from objective to competence, where the norm states it. | v1 |
| CQ11 | Which objectives have no competence stated by the norm? | The link is optional; its absence must be queryable, not hidden. | v1 |

## D. Frameworks and acts

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ12 | Which frameworks are in force in jurisdiction `{jurisdiction}`, and which complements which? | A jurisdiction can have several frameworks. | v1 |
| CQ13 | Which act established framework `{framework}`, and for which levels? | The legal source of a framework, without a legislation module. | v1 |
| CQ14 | Which official guidance accompanies objective `{code}`? | Guidance notes are official text and keep their order. | v1 |

## E. International connection

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ15 | Which ISCED 2011 level corresponds to level `{level}`? | The level anchor of the core. | v1 |
| CQ16 | Which objectives of jurisdiction `{jurisdiction}` fall at ISCED level `{isced}`? | A query that starts from the international side. | v1 |
| CQ17 | What is the CTDL-ASN representation of item `{item}`, and can framework `{framework}` be exported as a CASE package? | The two connections decided in ADR-0003. | v1 |

## F. Change over time

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ18 | Is item `{item}` in force? If not, what replaced it? | A new edition must not break old references. | v1, synthetic |

## G. What justifies the agnostic core

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ19 | In jurisdictions `{a}` and `{b}`, which objectives address the same general content topic at the same ISCED level? | The reason to separate a general topic from the topic in context. | pending |
| CQ20 | Which objectives require cognitive process `{process}` on topic `{topic}`? | The reason to decompose an objective into process, topic and condition. | pending |

## H. Frameworks derived from another

| # | Template | Rationale | Status |
|---|---|---|---|
| CQ21 | Which item of the original framework is the objective with code `{code}` of framework `{framework}` based on, and how? | An item of a derived framework is its own item, linked to the one it comes from by one of four relations. | v1 |
| CQ22 | How many objectives of framework `{framework}` hold each kind of relation to the framework it derives from? | The profile of a derivation: how much was kept, reworded, divided or made specific to a level. | v1 |
| CQ23 | Which objectives of framework `{framework}` are based on no item of the framework it derives from? | What the derived framework created. | v1 |
| CQ24 | Which objectives of the original framework, at levels `{levels}`, are reached by no objective of framework `{framework}`? | Whether the derived framework covers the original. | v1 |
| CQ25 | Which frameworks are derived from framework `{framework}`, and in which jurisdiction is each in force? | A jurisdiction inside another has its own framework. | v1 |
| CQ26 | How many groupings and content topics of framework `{framework}` are based on one of the framework it derives from, and how many are not? | What the derived framework added to the organisation of the original. | v1 |
| CQ27 | Which objectives does a framework suggest working together with the objective of code `{code}`? | A document can point from one objective to others, of the same framework or of one it complements. | v1 |

## To do

- Review by a teacher or a school manager: which questions would they ask that are missing here.
- Compare with the competency questions published by other curriculum ontologies.
