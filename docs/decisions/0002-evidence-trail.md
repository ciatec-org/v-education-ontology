---
status: accepted
date: 2026-12-01
decision-makers: Eduardo Dati Dias, Jean Orlando
---

# Evidence trail: source → dossier → ADR → ontology

## Context

Modelling choices must be scientifically defensible. A decision that cannot be traced to a published source is an opinion.

## Decision

| Where | Holds | Rule |
|---|---|---|
| `references.bib` | every cited source, with DOI or URL and access date | single bibliography; nothing is cited outside it |
| `sources/<id>/` | raw data that feeds the ontology, with origin, date, SHA-256 and licence | copyrighted files are not committed: link and hash only |
| `docs/research/` | one dossier per question: findings, options, comparison | every claim cites a `references.bib` key and says whether the primary source was read |
| `docs/decisions/` | ADRs: context, options, decision, consequences | short; cites the dossier; not edited once accepted |

1. The path to the original information is always recorded. A claim with a missing link in the chain does not enter.
2. A source read only through another source is marked `secondary`. A source not opened is marked `unverified` and cannot support a decision.
3. Every ontology term names the ADR that justifies it.

## Consequences

- Good: any term can be traced to the paper or standard behind it.
- Good: `references.bib` is ready for scientific publication.
- Bad: research is slower than deciding by intuition.

## Confirmation

- No citation key in `docs/` is missing from `references.bib`.
- No ADR is accepted without a dossier.
