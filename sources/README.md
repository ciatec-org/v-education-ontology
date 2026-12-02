# Sources

Everything the ontology is built from, each with a link to the original.

| Folder | Holds | Committed |
|---|---|---|
| [`br-inclusion/`](br-inclusion/README.md) | Brazilian norms on inclusion and special education: the Constitution, laws, decrees, resolutions, ordinances and opinions. Not loaded yet | yes |
| [`br-itinerarios/`](br-itinerarios/README.md) | Portaria MEC nº 1.432/2018: the skills of the formative itineraries of Ensino Médio | yes |
| [`br-bncc/`](br-bncc/README.md) | Official documents of the Brazilian national curriculum: the BNCC, BNCC Computing and the acts that establish them | yes |
| [`br-sp/`](br-sp/README.md) | Official documents of the Currículo Paulista, the curriculum of the State of São Paulo | yes |
| [`unesco-thesaurus/`](unesco-thesaurus/README.md) | The UNESCO Thesaurus as SKOS, a mapping target | yes |
| [`references/`](references/README.md) | Index of every entry in `references.bib`: original link, local copy and its hash | index only |
| `_local/` | Copies under copyright or too large for the repository | no |

## Rules

1. **Every source has a link to the original**, the retrieval date and, when a file is kept, its SHA-256.
2. **The original is the authority.** A copy here is for reproducibility and convenience.
3. **Official public documents are committed.** Documents under copyright stay in `_local/`; only their link and hash are committed.
4. **File names are kept as downloaded**, even when not in English.
5. One folder per source: `sources/<id>/`, with a `README.md` holding origin, date, hashes, licence and the key in `references.bib`.
