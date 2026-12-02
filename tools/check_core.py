"""Checks the core vocabulary against the rules of ADR-0004.

Run from the repository root:  python -P tools/check_core.py
"""
import sys
from pathlib import Path

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS

CORE = Namespace("https://w3id.org/v-edu/core/")
ROOT = Path(__file__).resolve().parent.parent
TERM_TYPES = (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty, RDFS.Datatype)
UPPER = ("purl.obolibrary.org/obo/BFO", "ontologydesignpatterns.org", "purl.org/nemo/gufo", "w3id.org/semanticarts")


def main() -> int:
    g = Graph()
    for f in sorted((ROOT / "ontology" / "core").glob("*.ttl")):
        g.parse(f)
    problems = []
    terms = {s for t in TERM_TYPES for s in g.subjects(RDF.type, t) if str(s).startswith(str(CORE))}
    for term in sorted(terms):
        name = str(term)[len(str(CORE)):]
        if not any(l.language == "en" for l in g.objects(term, RDFS.label)):
            problems.append(f"{name}: no English label")
        if not any(d.language == "en" for d in g.objects(term, SKOS.definition)):
            problems.append(f"{name}: no English definition")
        if not list(g.objects(term, CORE.decidedIn)):
            problems.append(f"{name}: no decision record")
        if (term, RDF.type, OWL.Class) in g:
            if not list(g.objects(term, CORE.kind)):
                problems.append(f"{name}: class without kind")
            if not name[0].isupper():
                problems.append(f"{name}: class name must start with a capital")
        elif (term, RDF.type, RDFS.Datatype) not in g and not name[0].islower():
            problems.append(f"{name}: property name must start in lower case")
    # vocabulary concepts and their schemes
    schemes = {s for s in g.subjects(RDF.type, SKOS.ConceptScheme) if str(s).startswith(str(CORE))}
    concepts = {s for s, o in g.subject_objects(RDF.type) if o in terms and str(s).startswith(str(CORE))}
    for item in sorted(schemes | concepts):
        name = str(item)[len(str(CORE)):]
        if not any(l.language == "en" for l in g.objects(item, SKOS.prefLabel)):
            problems.append(f"{name}: no English preferred label")
        if not any(d.language == "en" for d in g.objects(item, SKOS.definition)):
            problems.append(f"{name}: no English definition")
        if not list(g.objects(item, CORE.decidedIn)):
            problems.append(f"{name}: no decision record")
        if item in concepts and not any(s in schemes for s in g.objects(item, SKOS.inScheme)):
            problems.append(f"{name}: concept not in a scheme of the core")
    for scheme in schemes:
        seen = {}
        for c in g.subjects(SKOS.inScheme, scheme):
            for n in g.objects(c, SKOS.notation):
                if (str(n), n.datatype) in seen:
                    problems.append(f"{n}: notation repeated in {str(scheme)[len(str(CORE)):]}")
                seen[(str(n), n.datatype)] = c
    used = {x for triple in g for x in triple if isinstance(x, URIRef) and str(x).startswith(str(CORE))}
    for x in sorted(used - terms - schemes - concepts):
        if x != URIRef(str(CORE) + "0.1.0"):
            problems.append(f"{str(x)[len(str(CORE)):]}: used but not declared")
    for p in (RDFS.domain, RDFS.range, OWL.disjointWith, OWL.imports):
        if list(g.triples((None, p, None))):
            problems.append(f"{p}: not allowed in the core (ADR-0004)")
    for x in {x for triple in g for x in triple if isinstance(x, URIRef)}:
        if any(u in str(x) for u in UPPER):
            problems.append(f"{x}: upper-ontology term in the core (ADR-0004)")
    classes = sum(1 for t in terms if (t, RDF.type, OWL.Class) in g)
    print(f"terms: {len(terms)} ({classes} classes), vocabulary concepts: {len(concepts)} in {len(schemes)} schemes, triples: {len(g)}")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
