# Benchmarks

Existing standards, ontologies and national curricula published as data. They are not sources of this ontology: nothing here is imported or copied into it. They are kept for comparison and future reference.

Each folder has a `README.md` with the official links, the licence, the retrieval date and the hash of every file kept. Files under an open, stated licence are committed. The others stay in `benchmarks/_local/`, which is not committed; their link and hash are.

| Folder | What it is | Publisher | Files | Committed |
|---|---|---|---|---|
| [`oak-curriculum-ontology/`](oak-curriculum-ontology/README.md) | national curriculum as OWL + SKOS, with SHACL | Oak National Academy | 1 | yes |
| [`bbc-curriculum-ontology/`](bbc-curriculum-ontology/README.md) | own OWL ontology and instance data for the four UK nations | BBC | 3 | yes |
| [`acara-mrac/`](acara-mrac/README.md) | national curriculum as RDF using ASN and Dublin Core, with SPARQL | Australian Curriculum, Assessment and Reporting Authority (ACARA) | 2 | no |
| [`udir-grep/`](udir-grep/README.md) | national curriculum database with REST, JSON-LD and SPARQL | Utdanningsdirektoratet (Udir) | 4 | yes |
| [`slo-curriculum/`](slo-curriculum/README.md) | national curriculum as JSON with JSON Schema; not RDF | SLO | 3 | no |
| [`eperusteet/`](eperusteet/README.md) | national core curricula as JSON through a public API; not RDF | Opetushallitus (Finnish National Agency for Education) | 1 | no |
| [`ctdl-asn/`](ctdl-asn/README.md) | linked-data vocabulary for competency frameworks | Credential Engine | 3 | no |
| [`asn/`](asn/README.md) | RDF schema for learning standards; ancestor of CTDL-ASN | University of Washington Information School; D2L Corporation | 1 | yes |
| [`case/`](case/README.md) | exchange specification (UML model, REST/JSON); not linked data | 1EdTech Consortium | 5 | no |
| [`lrmi/`](lrmi/README.md) | RDF vocabulary to describe learning resources and their alignment to a framework | DCMI | 1 | yes |
| [`ontobncc/`](ontobncc/README.md) | OWL ontology of BNCC Computing with SWRL rules | Nascimento et al. | 0 | yes |
| [`isced/`](isced/README.md) | international classification of education levels; PDF and spreadsheet only | UNESCO Institute for Statistics | 3 | no |

The analysis of these cases is in [dossier 02](../docs/research/02-curriculum-core.md).

Related material kept elsewhere: the UNESCO Thesaurus is in `sources/unesco-thesaurus/`; articles are indexed in `sources/references/`.
