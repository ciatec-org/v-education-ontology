# 02. Agnostic curriculum core

**Status:** decided in [ADR-0003](../decisions/0003-curriculum-core.md). Researched 2026-12-01.

## Question

What is the country-agnostic model of a curriculum framework, and which international standards is it built on?

## Method

Literature review on five topics: ISCED, CASE, CTDL-ASN, national curricula published as data, and the academic literature. Every claim below comes from a source read on 2026-12-01. The sources behind the recommendation were read a second time to confirm what they say; `references.bib` records which ones.

## Findings

### ISCED: an anchor for stages, nothing more

- The versions in force are ISCED 2011 (levels) and ISCED-F 2013 (fields). A revision is under way and is expected to be completed by 2027 [@uis2025iscedfaq; @uis2026iscedrevision]. Any link to ISCED must name the version.
- ISCED classifies programmes and qualifications, not content. It has no years, subjects or learning objectives [@uis2012isced, §10, §50].
- No official linked-data version of the levels was found. The UN registry lists the classification as print and PDF only [@unsdIscedP].
- The document carries a copyright notice and no open licence [@uis2012isced]. Codes can be cited; republishing the text is not covered.
- The official mapping for Brazil dates from 2012/2013, before the BNCC [@uisBrazilMapping]:

  | National programme | ISCED-P 2011 |
  |---|---|
  | Early childhood, creche | 010 |
  | Early childhood, pré-escola | 020 |
  | Ensino Fundamental, years 1 to 5 | 100 |
  | Ensino Fundamental, years 6 to 9 | 244 |
  | Ensino Médio | 344 |

### CASE: an exchange format, not an ontology

- CASE 1.1 is a final release dated 24 January 2025 [@1edtech2025case]. It is a UML information model with a REST/JSON binding. There is no official RDF or OWL representation, and version 1.1 removed the optional JSON-LD support that 1.0 had [@1edtech2025caseimpl].
- The model is generic by design: one node type (`CFItem`) for everything, told apart by a free-text item type, plus ten fixed association types such as `isChildOf`, `precedes` and `replacedBy` [@1edtech2025case].
- Education level, subject and status are uncontrolled strings. No external classification is referenced [@1edtech2025case; @1edtech2025caseimpl].
- Official codes are a plain string (`humanCodingScheme`); identifiers are UUIDs [@1edtech2025case].
- The specification is free to read and royalty-free to implement, but grants no right to create derivatives of the documents [@1edtechLicense; @1edtechDerivatives].
- No national curriculum outside the United States was found published in CASE.

### CTDL-ASN: linked data, but flat

- CTDL-ASN is Credential Engine's competency vocabulary, namespace `https://purl.org/ctdlasn/terms/`, maintained in 2026 [@ce2026ctdlasn]. It descends from the Achievement Standards Network, whose schema is still online under CC BY 4.0 [@asnCore2023].
- It is a lightweight RDFS/SKOS-style vocabulary with no upper ontology [@ce2026ctdlasn].
- The model is a `CompetencyFramework` plus `Competency` nodes in a `hasChild` tree. There are no classes for stage, area, subject or content topic; the kind of node is a text label (`competencyCategory`) [@ce2026ctdlasn].
- It offers what a curriculum needs for exchange: `codedNotation` for official codes, alignment properties between frameworks, language-tagged text, and declared equivalences to seven CASE 1.0 properties [@ce2026ctdlasn].
- About a third of its terms are marked unstable, and the schema has no version number [@ce2026ctdlasn].
- Its level vocabulary mentions ISCED only in free text, with no link [@ce2026ctdlasn].
- Credential Engine itself describes CASE as system-to-system exchange and CTDL as linked open data [@ce2024explainer].
- The CTDL is stated to be CC BY 4.0 in a 2018 fact sheet that does not name CTDL-ASN [@ce2018factsheet].

### National curricula published as data

| Case | Form | Identifier | Alive |
|---|---|---|---|
| Oak National Academy, England [@oak2026ontology] | own OWL with SKOS and SHACL | readable slugs | yes, early and unstable |
| BBC, United Kingdom [@liu2014bbc] | own small OWL | opaque UUID | frozen since 2016 |
| ACARA, Australia [@acaraMrac] | RDF using ASN and Dublin Core | opaque UUID plus official code as notation | endpoint up, data from 2018-2019 |
| Udir Grep, Norway [@udirGrep] | own vocabulary, JSON and SPARQL | official code, URI and UUID | yes |
| SLO, Netherlands [@sloCurriculumBasis] | JSON, not RDF | immutable opaque UUID | yes |

Patterns these cases support:

1. **Three layers:** agnostic schema, statutory national content, provider content [@oak2026ontology].
2. **SKOS for the content hierarchy**, with a thin OWL layer for structure [@oak2026ontology].
3. **Official code as a notation, not as identity** [@acaraMrac; @udirGrep].
4. **Released items are immutable.** Change is handled by deprecation with replaces and replaced-by links [@sloCurriculumBasis; @udirGrep].
5. **An explicit builds-on relation** between objectives, and explicit ordering [@udirGrep].
6. **A node for jurisdiction × level × subject**, which is what makes a model multi-country [@liu2014bbc].

Patterns to avoid: the edition name inside class names [@udirGrep]; the kind of node stored only as text [@acaraMrac]; identifiers derived from the statement text [@oak2026ontology].

None of these cases showed an alignment to ISCED, CASE or CTDL-ASN.

### Literature

- Reviews find that educational ontologies are mostly built from scratch, by hand, and weakly evaluated. In a survey of about 81 ontologies, 55% reuse nothing and 27% were not evaluated at all [@wang2021survey]. Reviews of educational knowledge graphs report no accepted common structure and little use of shared vocabularies [@abusalih2024kg; @qu2024kg].
- No peer-reviewed ontology was found that separates a country-neutral core from national extensions.
- Two peer-reviewed works model the BNCC, both limited to BNCC Computing: an OWL ontology [@nascimento2026ontobncc] and a competency graph whose authors report finding no earlier BNCC graph [@sangali2025bncc]. Neither uses standard vocabularies.
- Competency ontologies disagree on what a competency is: a flat statement, a composition of skill and knowledge [@paquette2021comp2], or distinct kinds grounded in an upper ontology [@calhau2024coreo].
- The SKOS Primer gives the applicable modelling guidance: extend SKOS by subclassing, use notations for codes, and map across schemes with SKOS mapping properties [@w3c2009skosprimer].

### UNESCO sources added after the decision (2026-12-01)

**Glossary of Curriculum Terminology.** The final edition was obtained and read [@ibe2013glossary]: published by UNESCO-IBE in September 2013, 68 pages, about 94 defined terms, each with its source. It states its own limit: its purpose "is not to establish standard universally applicable definitions"; it is "a working reference tool". It carries a copyright notice and no open licence.

**UNESCO Thesaurus.** A SKOS data set of 4,500 concepts in five languages, under CC BY-SA 3.0 IGO, with permanent IRIs, downloads and a SPARQL endpoint [@unescoThesaurus]. Read from the file in `sources/unesco-thesaurus/`:

- It has linkable concepts for education levels: early childhood education, primary education, lower secondary education, upper secondary education. This fills the gap left by ISCED, which has no official linked-data version of its levels.
- It has concepts for subject areas (for example mathematics education) and for the domain itself (curriculum, educational objectives, skills, special needs education, inclusive education, accessibility, educational legislation).
- It has no concept for a learning outcome, and one concept related to competence. It indexes documents; it does not model the inside of a curriculum.
- It has no Portuguese labels and declares no mapping to any other vocabulary.

Consequence: both are sources to connect to, not models to adopt. The glossary is the reference for the definitions of core terms. The thesaurus is a fourth mapping target, for levels, subjects and general content topics.

## Options

| | Option | Assessment |
|---|---|---|
| A | Adopt CASE as the core | Not linked data; untyped; restrictive on derivatives. |
| B | Adopt CTDL-ASN as the core | Linked data, but flat and untyped; a third of the terms unstable; no version to pin. |
| C | Own thin core in SKOS and OWL, mapped to CTDL-ASN, exported to CASE, stages anchored to ISCED | Typed, validated, and still connected to the three standards. More work up front. |

## Recommendation

**Option C.**

1. **Own core, small and typed.** Items are instances of core classes that specialise `skos:Concept`; the hierarchy is SKOS; a thin OWL layer holds the structure. This is the pattern of the only recent case built this way [@oak2026ontology] and follows the SKOS guidance [@w3c2009skosprimer].
2. **CTDL-ASN as the linked-data mapping target.** A published mapping from each core term to its CTDL-ASN counterpart.
3. **CASE as an export format.** A documented transformation produces a CASE package per framework. Nothing from the CASE documents is copied into the ontology.
4. **ISCED as the stage anchor.** The core defines its own level concepts and records the ISCED 2011 code as a notation, version-qualified, so the 2027 revision can be added beside it.
5. **Lifecycle rules from the cases:** official code as notation; released items immutable; replaces and replaced-by between editions; explicit builds-on and order.

Candidate core entities, each supported by several sources and to be fixed in the ADR: framework, jurisdiction, level, subject, grouping, content topic, learning objective, competence.

## Open points

1. **Identifier style.** The cases split: opaque (ACARA, SLO, BBC) or readable (Oak, Udir). Belongs to dossier 01.
2. **Content topic with or without context.** The BBC model separates a topic in general from the topic within a programme [@liu2014bbc]. Decide whether the core needs both.
3. **What a competence is** in the core: a statement, or something decomposed.
4. **Agnostic definitions.** The UNESCO-IBE glossary is the natural source [@ibe2013glossary]. The final edition is now in hand; its use as the reference for core definitions awaits a decision.
5. **Licences to confirm:** reuse of ISCED codes; whether a published mapping to CASE needs agreement with 1EdTech; the current licence of CTDL-ASN by name.
6. **Not verified:** the credreg.net documentation of CTDL-ASN (blocked); the version 9 files of the Australian curriculum; any official machine-readable BNCC from the Ministry of Education (none found).
