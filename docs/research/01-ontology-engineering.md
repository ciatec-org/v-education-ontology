# 01. Ontology engineering: the minimum to start

**Status:** decided in [ADR-0004](../decisions/0004-method-identifiers-upper-ontology.md). Researched 2026-12-01.

## Question

Which practices, which identifier policy and which upper-ontology position do we adopt before modelling the curriculum core? Only what is needed to start.

## Method

Literature review on three topics: engineering practice, identifiers and upper ontologies. Every claim comes from a source read on 2026-12-01. The sources behind the recommendations were read a second time to confirm what they say; `references.bib` records which ones.

## A. Method

### Findings

- No methodology dominates. Of 32 published ontologies reviewed, 56% used a custom process [@kotis2020methodologies].
- The methodologies read share one core: competency questions as requirements, then as executable tests, in short cycles with reuse and documentation [@presutti2009xd; @falbo2014sabio].
- In a survey of 63 ontology engineers, 90.5% use competency questions for requirements and 68.3% for testing; 63.4% rarely or never record their rationale [@monfardini2023cq]. Half of the respondents were Brazilian, so its ranking of methodologies is not representative.
- LOT is the best-documented maintained option for a small vocabulary published on the web: requirements, implementation in sprints, publication, maintenance [@poveda2022lot].
- SABiO, from Brazil, separates the conceptual model from its machine-readable form and traces each competency question to the elements that answer it [@falbo2014sabio].
- W3C sources support the chosen architecture: SKOS concepts are individuals, kept apart from OWL classes; mapping across schemes uses SKOS mapping properties, not OWL identity [@w3c2009skosref; @w3c2009skosprimer]. SHACL validates data [@w3c2017shacl]. Semantic restrictions are kept to the minimum that works [@w3c2017dwbp].
- Mappings are published with a justification each, in SSSOM [@matentzoglu2022sssom].
- Every term carries a label and a definition, and the ontology carries licence, creators and version [@garijo2020fair; @w3c2017dwbp].
- An automated pitfall scan is cheap and widely cited [@poveda2014oops].
- No source opened defines a minimum credible evaluation. The list below is a synthesis of what the methodologies have in common, not a quoted standard.

### Recommendation

Follow LOT as the reference methodology, and adopt on day one:

| Practice | Source |
|---|---|
| Written purpose, scope and prioritised competency questions | [@poveda2022lot; @falbo2014sabio] |
| One line of rationale per question and per decision | [@monfardini2023cq] |
| Each question as a query with sample data and expected result, re-run on every change | [@presutti2009xd; @falbo2014sabio] |
| SKOS hierarchy, thin OWL schema kept separate, SHACL for data | [@w3c2009skosref; @w3c2017shacl] |
| Reuse terms, not whole imports | [@w3c2017dwbp] |
| Label and definition on every term; licence, creators, version on the ontology | [@garijo2020fair] |
| Git, semantic versioning, changelog | [@poveda2022lot; @w3c2017dwbp] |
| Mappings as SKOS matches, with justification, in SSSOM | [@w3c2009skosref; @matentzoglu2022sssom] |
| Pitfall scan on the OWL layer | [@poveda2014oops] |
| Domain-expert review of each cycle | [@falbo2014sabio; @kotis2020methodologies] |

Postponed until the first public release: content negotiation, generated HTML documentation, registry listings.

## B. Identifiers, namespace and versions

### Findings

- Guidance converges: an IRI is permanent and never reused; no version, owner or file extension in it; retire by deprecation, never by deletion [@bernerslee1998cool; @isa2013uris; @mcmurry2017identifiers; @oboPrinciple19].
- A name that embeds a classification binds the identifier to that classification [@bernerslee1998cool]. Meaning should not be embedded unless it is unchangeable [@mcmurry2017identifiers]. An official code such as `EF05MA03` embeds stage, year and subject.
- Opaque term names hurt usability of an ontology [@garijo2020fair].
- These two positions are compatible if terms and data items are treated differently. No source states this as a rule; it is an inference from the two and from practice.
- Counterpoint: one source recommends reusing existing identifiers [@isa2013uris], which would favour the official code in the IRI.
- Curriculum publishers keep code and identity apart, and link editions by replaces and replaced-by [@udirGrep; @sloCurriculumBasis].
- Hash namespaces suit small stable vocabularies; slash namespaces suit large or growing sets [@w3c2008cooluris].
- Versions belong in ontology metadata, not in term IRIs [@w3c2012owl2; @semicStyleGuide; @garijo2020fair].
- A change of meaning requires a new term; editorial fixes do not [@oboPrinciple19].
- w3id.org is a redirection service run by a community group; registration is a pull request, and a claimed name is a long-term commitment [@w3idService].
- One documented project separates the schema namespace from the national-content namespace under one prefix, with no year in either [@oak2026ontology].

### Recommendation

| # | Rule | Source |
|---|---|---|
| 1 | Term IRIs (classes, properties): readable English names, never renamed after release. | [@garijo2020fair] |
| 2 | Data-item IRIs (objectives, competences, topics): opaque, minted, never the official code. | [@mcmurry2017identifiers; @bernerslee1998cool] |
| 3 | The official code is a `skos:notation`. | [@w3c2009skosref; @udirGrep] |
| 4 | One namespace for the core and one per country, under a single prefix, with no organisation name. | [@oak2026ontology; @isa2013uris] |
| 5 | Slash namespaces throughout. | [@w3c2008cooluris] |
| 6 | No edition, year or version in any term or item IRI. The edition is a property of the item. | [@isa2013uris; @semicStyleGuide] |
| 7 | The ontology and each country data set are versioned as a whole, with semantic versioning. | [@w3c2012owl2; @garijo2020fair] |
| 8 | A change of meaning mints a new IRI; an editorial fix keeps it. Nothing released is deleted. | [@oboPrinciple19; @mcmurry2017identifiers] |
| 9 | Deprecated items are flagged and point to their replacement. | [@w3c2012owl2; @sloCurriculumBasis] |
| 10 | Resolver: w3id.org, with two maintainers. Each release archived with a DOI. | [@w3idService; @garijo2020fair] |
| 11 | Language is a tag on the text, never part of the IRI. | [@w3c2009skosref] |

## C. Upper ontology

### Findings

- No education standard or curriculum ontology opened commits to an upper ontology. They build on SKOS, schema.org and Dublin Core [@oak2026ontology; @ce2026ctdlasn].
- SKOS leaves the question open: a concept is a unit of thought, and the specification makes no statement on its relation to OWL classes [@w3c2009skosref].
- The landscape is moving. BFO, DOLCE and TUpper are published parts of ISO/IEC 21838; UFO is in approval, with publication listed for January 2027 [@iso21838part5].
- Benefit is shown by one experiment: groups using a foundational ontology invented significantly fewer new relations [@keet2010foundational].
- Cost is concrete: eight experts classifying 46 entities under an upper ontology matched the reference 51% of the time [@stevens2018expert].
- Late alignment in a separate, non-normative module is established practice. The W3C sensor ontology moved its upper-ontology alignment into a separate file so the core can be used independently [@w3c2017ssn]. A mature ontology was aligned to BFO after the fact, as a separate artefact [@abney2025gistbfo].
- The competence ontology grounded in UFO reports that grounding exposed category errors in an existing skills classification [@calhau2024coreo].
- gUFO, the lightweight implementation of UFO, has no dedicated class for documents or norms in the part of its documentation read [@gufo2019].

### Recommendation

**Postpone, with safeguards.** There is no interoperability gain today from committing, the most relevant candidate is about to change status, and late alignment has worked elsewhere.

Safeguards in the core, from today. They are an inference from the sources, not published rules:

1. **A statement is not the thing it describes.** A learning objective is normative text; the capacity it describes belongs to a person. One IRI never stands for both.
2. **Required type and personal instance are different entities.** "Competence required at a level" is not "this learner's competence".
3. **SKOS concepts stay individuals.** No concept is also a class.
4. **`skos:broader` is not overloaded.** Part-of-framework, specialisation and grouping are distinct relations.
5. **Minimal OWL axioms.** No disjointness or global domain and range that prejudge what kind of thing a class is.
6. **No imports from any upper ontology** in the core.
7. **Alignment lives in a separate, non-normative file** that imports the core.
8. **One plain line per core class** saying what kind of thing it is: text, role, capacity, process, grouping.

Triggers to reopen:

- ISO/IEC 21838-5 is published.
- Work starts on the legislation or accessibility module.
- A partner, funder or regulator requires a named upper ontology.

## Open points

Settled in ADR-0004: the opaque identifier is a UUID (no source settles the form; precedent favours it [@sloCurriculumBasis]); the prefix is `v-edu`; the language tag is `pt-BR` (guidance prefers the shortest tag, `pt`, but `pt-BR` keeps Brazilian and European Portuguese distinct).

**Not verified:** the full ISA study report; the article text of LOT and OOPS! (publisher blocked); the journal versions of the two upper-ontology experiments.
