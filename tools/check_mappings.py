"""Checks the SSSOM mapping files in ontology/mappings.

Run from the repository root:  python -P tools/check_mappings.py

Checks, for every file: the required metadata and columns; that every subject is a term of this
ontology (or a reused SKOS or Dublin Core term); that every object exists in the local copy of
the target; and that every core term appears in the mapping to CTDL-ASN.
"""
import json
import sys
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS

ROOT = Path(__file__).resolve().parent.parent
MAPPINGS = ROOT / "ontology" / "mappings"
CORE = "https://w3id.org/v-edu/core/"
REQUIRED_COLUMNS = ("subject_id", "predicate_id", "object_id", "mapping_justification", "ext_review_stage")
STAGES = {"awaiting-review", "in-review", "validated"}  # ADR-0008
REQUIRED_METADATA = ("mapping_set_id", "license", "curie_map")
PREDICATES = {"skos:exactMatch", "skos:broadMatch", "skos:narrowMatch", "skos:closeMatch", "skos:relatedMatch"}
BUILT_IN = {"skos": "http://www.w3.org/2004/02/skos/core#", "sssom": "https://w3id.org/sssom/",
            "semapv": "https://w3id.org/semapv/vocab/"}
NO_TERM = "sssom:NoTermFound"
CTDL_ASN = ROOT / "benchmarks" / "_local" / "ctdl-asn" / "ctdlasn-schema.jsonld"
THESAURUS = ROOT / "sources" / "unesco-thesaurus" / "unesco-thesaurus.ttl"


def read(path):
    """Returns (metadata, curie map, rows). The metadata block is simple enough to read without a YAML parser."""
    meta, curies, rows, columns, in_map = {}, dict(BUILT_IN), [], None, False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            text = line[1:].rstrip()
            if text.strip() == "curie_map:":
                in_map, meta["curie_map"] = True, True
            elif in_map and text.startswith("   "):
                key, value = text.strip().split(": ", 1)
                curies[key] = value.strip('"')
            else:
                in_map = False
                if ": " in text and not text.strip().startswith("-") and not text.startswith("     "):
                    key, value = text.strip().split(": ", 1)
                    meta[key] = value.strip('"')
        elif columns is None:
            columns = line.split("\t")
        elif line:
            rows.append(dict(zip(columns, line.split("\t"))))
    return meta, curies, columns or [], rows


def expand(curie, curies):
    prefix, local = curie.split(":", 1)
    return curies[prefix] + local if prefix in curies else None


def own_terms():
    g = Graph()
    for folder in ("core", "br"):
        for f in sorted((ROOT / "ontology" / folder).glob("*.ttl")):
            if f.name in ("bncc-2018.ttl", "bncc-computacao-2022.ttl", "acts.ttl"):
                continue
            g.parse(f, format="turtle")
    subjects = {str(s) for s in g.subjects() if isinstance(s, URIRef)}
    types = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, RDFS.Datatype)
    core_terms = {str(s) for t in types for s in g.subjects(RDF.type, t) if str(s).startswith(CORE)}
    return subjects, core_terms


def targets():
    known = {}
    if CTDL_ASN.exists():
        data = json.loads(CTDL_ASN.read_text(encoding="utf-8"))
        ids = {x["@id"] for x in data["@graph"]}
        known["https://purl.org/ctdlasn/terms/"] = {"https://purl.org/ctdlasn/terms/" + i.split(":", 1)[1] for i in ids if i.startswith("ceasn:")}
    if THESAURUS.exists():
        t = Graph().parse(THESAURUS, format="turtle")
        known["http://vocabularies.unesco.org/thesaurus/"] = {str(s) for s in t.subjects() if isinstance(s, URIRef)}
    return known


def main():
    subjects, core_terms = own_terms()
    known = targets()
    problems, notes = [], []
    if "https://purl.org/ctdlasn/terms/" not in known:
        notes.append("CTDL-ASN schema not found locally (benchmarks/_local): objects of that mapping were not checked")
    for path in sorted(MAPPINGS.glob("*.sssom.tsv")):
        meta, curies, columns, rows = read(path)
        for key in REQUIRED_METADATA:
            if key not in meta:
                problems.append(f"{path.name}: metadata without {key}")
        for column in REQUIRED_COLUMNS:
            if column not in columns:
                problems.append(f"{path.name}: no column {column}")
        seen, mapped = set(), set()
        for n, row in enumerate(rows, start=2):
            where = f"{path.name} row {n}"
            if any(not row.get(c) for c in REQUIRED_COLUMNS):
                problems.append(f"{where}: empty required field")
                continue
            if row["predicate_id"] not in PREDICATES:
                problems.append(f"{where}: predicate {row['predicate_id']} not allowed")
            if row["ext_review_stage"] not in STAGES:
                problems.append(f"{where}: unknown review stage {row['ext_review_stage']}")
            if row["ext_review_stage"] == "validated" and not (row.get("reviewer_label") or row.get("reviewer_id")):
                problems.append(f"{where}: validated with no reviewer")
            triple = (row["subject_id"], row["predicate_id"], row["object_id"])
            if triple in seen:
                problems.append(f"{where}: repeated mapping")
            seen.add(triple)
            s = expand(row["subject_id"], curies)
            if s is None:
                problems.append(f"{where}: unknown prefix in {row['subject_id']}")
            elif s.startswith("https://w3id.org/v-edu/") and s not in subjects:
                problems.append(f"{where}: subject {row['subject_id']} is not a term of this ontology")
            mapped.add(s)
            if row["object_id"] == NO_TERM:
                if not row.get("comment"):
                    problems.append(f"{where}: no term found, and no reason given")
                continue
            o = expand(row["object_id"], curies)
            if o is None:
                problems.append(f"{where}: unknown prefix in {row['object_id']}")
                continue
            for namespace, terms in known.items():
                if o.startswith(namespace) and o not in terms:
                    problems.append(f"{where}: object {row['object_id']} does not exist in the target")
        if path.name == "core-ctdl-asn.sssom.tsv":
            for term in sorted(core_terms - mapped):
                problems.append(f"{path.name}: core term {term[len(CORE):]} has no row")
        stages = {s: sum(1 for r in rows if r.get("ext_review_stage") == s) for s in sorted(STAGES)}
        print(f"{path.name}: {len(rows)} rows, {sum(1 for r in rows if r['object_id'] == NO_TERM)} with no counterpart, stages {stages}")
    for n in notes:
        print("NOTE", n)
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
