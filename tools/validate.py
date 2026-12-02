"""Validates the data of every layer against the SHACL shapes (ADR-0015).

Run from the repository root:  python -P tools/validate.py [--warnings]

Reads   ontology/*/*.ttl (not the mappings) as the data, shapes/*.ttl as the rules.
Prints  the results grouped by rule, with a few of the items concerned.
Exits   1 if there is any violation. Warnings do not fail; --warnings lists them like violations.

The property rules are checked by pyshacl. The SPARQL rules (sh:sparql) are checked here: a SHACL
engine runs such a query once for every item, which takes too long on a graph of this size, so each
query is run once for all the items the shape targets. The rule and its result are the same.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Namespace
from rdflib.namespace import RDF, SH, SKOS

ROOT = Path(__file__).resolve().parent.parent
CORE = Namespace("https://w3id.org/v-edu/core/")
EXAMPLES = 4


def load(folder):
    g = Graph()
    for f in sorted(folder.rglob("*.ttl")):
        if "mappings" not in f.parts:
            g.parse(f, format="turtle")
    return g


def name(data, node):
    key = data.value(node, CORE.lookupKey) or data.value(node, SKOS.notation)
    return str(key) if key else str(node)


def sparql_rules(shapes):
    """The SPARQL constraints of the shapes, as (severity, message, query for every target at once)."""
    rules = []
    for shape, constraint in shapes.subject_objects(SH.sparql):
        targets = [f"{{ ?this a <{c}> }}" for c in shapes.objects(shape, SH.targetClass)]
        targets += [f"{{ ?this <{p}> ?anyValueOfTheTarget }}" for p in shapes.objects(shape, SH.targetSubjectsOf)]
        if not targets:
            sys.exit(f"{shape}: a SPARQL rule with no target")
        prefixes = "".join(f"PREFIX {shapes.value(d, SH.prefix)}: <{shapes.value(d, SH.namespace)}>\n"
                           for ontology in shapes.objects(constraint, SH.prefixes)
                           for d in shapes.objects(ontology, SH.declare))
        select = str(shapes.value(constraint, SH.select)).replace("$this", "?this")
        select = re.sub(r"^\s*SELECT\b", "SELECT DISTINCT", select, count=1)
        select = re.sub(r"WHERE\s*\{", "WHERE { " + " UNION ".join(targets) + " ", select, count=1)
        severity = str(shapes.value(constraint, SH.severity) or SH.Violation).rsplit("#", 1)[-1]
        message = str(shapes.value(constraint, SH.message) or shape)
        rules.append((severity, message, prefixes + select))
    return rules


def main():
    data = load(ROOT / "ontology")
    shapes = load(ROOT / "shapes")
    found = defaultdict(set)

    def record(severity, message, focus):
        framework = data.value(data.value(focus, SKOS.inScheme), CORE.lookupKey)
        found[(severity, message)].add((str(framework or "-"), name(data, focus)))

    rules = sparql_rules(shapes)
    for severity, message, query in rules:
        for row in data.query(query):
            record(severity, message, row[0])

    plain = Graph()
    for triple in shapes:
        if triple[1] != SH.sparql:
            plain.add(triple)
    _, report, text = validate(data, shacl_graph=plain, inference="none", allow_warnings=True)
    if not isinstance(report, Graph):
        sys.exit(f"the shapes could not be applied: {text}")
    for result in report.subjects(RDF.type, SH.ValidationResult):
        severity = str(report.value(result, SH.resultSeverity)).rsplit("#", 1)[-1]
        record(severity, str(report.value(result, SH.resultMessage) or ""), report.value(result, SH.focusNode))

    violations = sum(len(v) for (s, _), v in found.items() if s == "Violation")
    warnings = sum(len(v) for (s, _), v in found.items() if s == "Warning")
    print(f"data: {len(data)} triples | shapes: {len(list(shapes.subjects(RDF.type, SH.NodeShape)))}, "
          f"{len(rules)} of their rules in SPARQL | violations: {violations} | warnings: {warnings}")
    for (severity, message), items in sorted(found.items(), key=lambda kv: (kv[0][0], -len(kv[1]))):
        by_framework = defaultdict(int)
        for framework, _ in items:
            by_framework[framework] += 1
        print(f"\n{severity}: {message}\n  {len(items)} — " + ", ".join(f"{f}: {n}" for f, n in sorted(by_framework.items())))
        if severity == "Violation" or "--warnings" in sys.argv:
            for _, item in sorted(items)[:EXAMPLES]:
                print(f"    {item}")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
