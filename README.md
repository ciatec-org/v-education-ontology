# v-education-ontology

A country-agnostic ontology for education, with country layers on top. The first country layer is Brazil; the first state layer is São Paulo.

## Status

Version 1. It holds a core vocabulary for curricula, a layer for Brazil and a layer for the State of São Paulo. All competency questions pass, and the data of every layer validates against the SHACL shapes with no violation.

| Layer | Framework | Holds |
|---|---|---|
| Brazil | BNCC (2018) | 1,580 objectives, 105 specific and 10 general competences, 113 groupings, 773 knowledge objects |
| Brazil | BNCC Computação (2022) | 141 objectives, 18 competences and premises, 12 groupings, 62 knowledge objects |
| Brazil | References for the formative itineraries (Portaria MEC nº 1.432/2018) | 72 skills, 4 structuring axes, 5 itineraries |
| Brazil | National parameters for the formative itineraries (Resolução CNE/CEB nº 4/2025) | 10 common competences, 21 specific learning objectives, 81 skills |
| São Paulo | Currículo Paulista, Educação Infantil and Ensino Fundamental (2019) | 1,954 objectives, 117 groupings, 798 knowledge objects |
| São Paulo | Currículo Paulista, Ensino Médio (2020) | 193 skills, 21 competences, 16 groupings, 643 knowledge objects, and the 72 itinerary skills |
| São Paulo | Educação Digital e Midiática, complement to the Currículo Paulista (2025) | 141 skills with guidance, 7 competences, 12 groupings, 61 knowledge objects |

Every item of the São Paulo layer is its own item, linked to the national item it comes from: it restates, adapts, unfolds or specifies it for one level. Every item carries the file, the page and the hash it was read from.

Needs `rdflib`, `pyshacl` and, for extraction, `pymupdf`. From the repository root:

```
python -P tools/check_core.py          # rules of the core vocabulary
python -P tools/br_bncc/build_rdf.py   # data/br -> ontology/br
python -P tools/br_sp/build_rdf.py     # data/br-sp -> ontology/br-sp
python -P tools/run_cqs.py             # competency questions
python -P tools/validate.py            # SHACL shapes over every layer (about seven minutes)
python -P tools/check_mappings.py      # mapping files
```

Export a framework, or a selection of it, to CASE or CTDL-ASN. Filters are optional and can be repeated; exports are not kept in the repository:

```
python -P tools/export.py --format case --framework bncc-2018 --level EF-5 --subject MA --out exports/ma5.json
python -P tools/export.py --format ctdl-asn --framework bncc-2018 --code EF05MA03 --out exports/one.ttl
```

## Build order

| Step | Topic | Output |
|---|---|---|
| 1 | Ontology engineering practices and upper ontologies, only what is needed to start | [dossier 01](docs/research/01-ontology-engineering.md) |
| 2 | Agnostic curriculum core | [dossier 02](docs/research/02-curriculum-core.md) |
| 3 | Brazil layer with the BNCC | [dossier 03](docs/research/03-brazil-layer.md) |
| later | Accessibility (UDL), connected to the curriculum core | new dossier |
| later | Legislation, connected to curriculum and accessibility | new dossier |

Scope and order: [ADR-0001](docs/decisions/0001-scope-and-build-order.md).

## How decisions are made

**source → dossier → ADR → ontology.** Every ontology term traces back to the original source. See [ADR-0002](docs/decisions/0002-evidence-trail.md).

| Path | Holds |
|---|---|
| `references.bib` | every cited source |
| `sources/` | raw input data, with origin, date, hash and licence |
| `docs/research/` | one dossier per question |
| `docs/decisions/` | ADRs |
| `docs/competency-questions/` | the acceptance tests: templates in `core.md`, applied per country in its own language |
| `ontology/core/` | the core vocabulary |
| `ontology/br/` | the Brazil layer: its vocabularies, its frameworks, the acts, and the registry of identifiers |
| `ontology/mappings/` | links to CTDL-ASN and to the UNESCO Thesaurus, in SSSOM |
| `shapes/` | SHACL shapes, one file per layer: what every item must carry |
| `ontology/br-sp/` | the layer of the State of São Paulo: the three frameworks of the Currículo Paulista, derived from the national ones |
| `tools/br_itineraries/` | extraction of the two national documents on the formative itineraries |
| `tools/br_sp/` | extraction of the Currículo Paulista and its links to the BNCC |
| `data/br-sp/` | what that extraction produces |
| `tests/cq/` | the competency questions as queries |
| `tools/` | checks |
| `tools/br_bncc/` | deterministic extraction of the BNCC from the official PDFs; rules in `METHOD.md` |
| `data/br/` | what the extraction produces; never edited by hand |
| `benchmarks/` | existing standards and curricula published as data, kept for comparison |

## Known limits of this version

`python -P tools/validate.py --warnings` reports no violation and these warnings:

- 72 skills of the formative itineraries, as the Currículo Paulista prints them, are in no grouping. They are linked to the national skills, which are grouped.
- 28 competences of the Ensino Médio and digital frameworks of the Currículo Paulista have no source page recorded.
- The three frameworks of the State of São Paulo have no establishing act recorded.
- Three objectives of the Currículo Paulista have no asterisk and no national counterpart: `EF01LP27`, `EF05CI14`, `EI01TS04`.
- The ten general competences of the BNCC have no level: they hold for all of basic education.

Also: the mapping files are at the stage `awaiting-review`; end-of-line hyphens decided with no evidence in the document are listed in each extraction file under `hyphenation`; the file of Portaria MEC nº 1.432/2018 is a copy, described in `sources/br-itinerarios/README.md`.

## Authors

Eduardo Dati Dias (CIATec; Arcade Metrics) and Jean Orlando (WEMOGA; VUOO).

## Licence

[CC BY 4.0](LICENSE) for everything authored here ([ADR-0007](docs/decisions/0007-licence.md)). Material in `sources/` and `benchmarks/` keeps the licence stated in each folder.
