# 03. Brazil layer with the BNCC

**Status:** decided in [ADR-0005](../decisions/0005-brazil-layer.md). Analysed 2026-12-01.

## Question

How does the Brazil layer specialise the core, and how is the BNCC loaded into it?

## Method

No literature review. The findings come from a deterministic extraction of the two official PDFs, with page and file hash for each item [@mec2018bncc; @cne2022computacao]. The extraction pipeline and the PDFs move into this repository as the first implementation step; the counts below then become tests.

## Decided

- The layer is named `br`. Texts carry the language tag `pt-BR` ([ADR-0004](../decisions/0004-method-identifiers-upper-ontology.md)).

## Findings

### What the BNCC contains

| Element | BNCC 2018 | BNCC Computing 2022 |
|---|---|---|
| General competences | 10 | 0 |
| Specific competences | 105 | 18 |
| Groupings | 113 | 12 |
| Knowledge objects | 773 | 62 |
| Skills and learning objectives | 1,580 | 141 |
| Guidance notes | 0 | 144 |

There are two framework documents. The second declares itself a complement to the first.

### Mapping to the core

| BNCC element | Core entity ([ADR-0003](../decisions/0003-curriculum-core.md)) | Note |
|---|---|---|
| BNCC 2018; BNCC Computing 2022 | framework | Two frameworks; one complements the other. |
| Brazil | jurisdiction | |
| Etapa (EI, EF, EM); year; age group | level | Several tiers. See finding 1. |
| Área; componente curricular | subject | Two tiers. See finding 2. |
| Unidade temática, eixo, campo de atuação, prática de linguagem, campo de experiências, práticas, enunciado geral | grouping | Seven kinds. See finding 3. |
| Objeto de conhecimento | content topic in context | Ensino Fundamental only. See finding 4. |
| Habilidade; objetivo de aprendizagem e desenvolvimento | learning objective | Official code as notation. |
| Competência geral; competência específica | competence | See finding 5. |
| Explicação and exemplos (Computing) | none yet | See finding 6. |
| Establishing acts (CNE resolutions and opinions) | source of the framework | As decided in ADR-0001. |

Every BNCC element has a place in the core. No element forces a Brazil-specific class. What is Brazil-specific is vocabulary: the kinds of grouping, the names of stages, the denominations.

### Where the BNCC tests the core

1. **Level has several tiers, and an objective can span levels.**
   - Stage, then year (Ensino Fundamental, 1 to 9) or age group (Educação Infantil, three groups). Ensino Médio has no year breakdown.
   - 330 of the 1,304 Ensino Fundamental skills apply to more than one year. The spans are years 1-2, 1-5, 3-5, 6-7, 6-9 and 8-9.
   - The core needs a level hierarchy and a many-to-many link between objective and level.

2. **Subject has two tiers, and either can be absent.**
   - Ensino Fundamental: area and component. Ensino Médio: area only, except Portuguese. Computing: component with no area. Educação Infantil: neither.

3. **Kinds of grouping are national.**
   - Seven kinds across the two documents. Groupings nest (37 have a parent), and 533 Ensino Fundamental skills belong to two groupings.
   - The core holds one grouping entity with a type; the list of types belongs to the country layer.

4. **Content topics exist only in Ensino Fundamental, and are not bound to a year.**
   - 773 plus 62 objects, all in Ensino Fundamental. Educação Infantil and Ensino Médio have none.
   - An object is bound to a component. The year comes from the skills that address it: 572 of the 773 are addressed in one year only, 201 in two to nine years.
   - A skill addresses one to six objects.
   - In Computing, objects nest (31 have a parent) and four have no skill.

5. **The link from objective to competence is stated only in Ensino Médio.**
   - All 209 Ensino Médio skills name one to three specific competences. No Ensino Fundamental or Educação Infantil item names any.
   - The link is optional in the core. Filling it for Ensino Fundamental would be curation.

6. **Guidance notes are official text with no core entity.**
   - Computing prints an explanation and examples for each skill: 144 rows for 141 skills, in order.

7. **Educação Infantil plays by other rules.**
   - Five fields of experience stand where subjects would be. Items are called learning and development objectives, and are organised by age group.

8. **The BNCC states no progression between skills.**
   - The builds-on relation of the core stays empty. Filling it is curation.

### Alignment of levels to ISCED

From the official mapping, which predates the BNCC [@uisBrazilMapping]:

| BNCC | ISCED-P 2011 | Fit |
|---|---|---|
| Educação Infantil, age groups 1 and 2 (birth to 3 years 11 months) | 010 | close: the official mapping puts creche at ages 0 to 3 |
| Educação Infantil, age group 3 (4 years to 5 years 11 months) | 020 | close |
| Ensino Fundamental, years 1 to 5 | 100 | exact |
| Ensino Fundamental, years 6 to 9 | 244 | exact |
| Ensino Médio | 344 | exact |

Individual years have no ISCED counterpart.

## Recommendation

1. **No Brazil-specific classes.** The Brazil layer is data plus three small vocabularies: kinds of grouping, level names, and official denominations (for example `premissa`, used in Computing for Educação Infantil).
2. **Adjust the core before loading**, from findings 1 to 6:
   - level is hierarchical, and an objective links to one or more levels;
   - subject is hierarchical and optional;
   - grouping has a type and a parent;
   - content topic in context is bound to a subject, not to a level;
   - the link from objective to competence is optional;
   - a guidance note attached to an objective, ordered, with explanation and examples.
3. **Fields of experience are groupings**, not subjects. They organise objectives; they are not disciplines.
4. **Load both frameworks, all stages:** 1,721 objectives.
5. **Pipeline.** The deterministic extractors and the official PDFs live in this repository. One further step produces the RDF of this ontology.
6. **Identifier registry.** Each item receives a UUID once. A registry file in this repository maps the item's source key to the UUID and is never regenerated.
7. **Lookup key.** Each item keeps a readable key made of the framework and the official code (for example `bncc-2018/EF05MA03`), as a secondary identifier.
8. **Language.** Source texts are loaded in `pt-BR` only. No official English translation of the BNCC was looked for; none is assumed.

## Open points

1. **Phase inside Ensino Fundamental.** The BNCC speaks of initial and final years, and the ISCED split falls exactly there. The extracted data has no such tier. Settled in ADR-0005: it is added as a level.
2. **Footnotes on skills.** A few skills carry a printed note. Keep as a plain note.
3. **Translation.** Whether to add English labels to Brazil vocabulary terms, and who reviews them.
4. **Not verified here:** the Currículo Paulista, which reuses BNCC codes with different content. It is a second framework in the same jurisdiction and will test the identifier rules.
