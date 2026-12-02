"""Exports a framework, or a selection of it, to CTDL-ASN or to a CASE package.

Run from the repository root:

    python -P tools/export.py --format case --framework bncc-2018 --level EF-5 --subject MA --out exports/ma5.json
    python -P tools/export.py --format ctdl-asn --framework bncc-2018 --code EF05MA03 --out exports/one.ttl

Filters (all optional, combined with AND; a filter can be repeated):
    --level     a level of the country layer, by local name (EF, EF-initial, EF-5, EI-03, EM); includes its sub-levels
    --subject   a subject, by local name (MA, area-MAT, LP, CO); includes its sub-subjects
    --code      an official code (EF05MA03)
With no filter, the whole framework is exported.

What is exported: the selected learning objectives and everything they link to (groupings and their
parents, content topics, competences, guidance notes). Only the norm; no curation.

The ontology is the source of truth. An export is a derived copy in a poorer model: what the target
cannot express is left out and reported at the end. Exports are not kept in the repository.

CTDL-ASN: only the terms listed in ontology/mappings/core-ctdl-asn.sssom.tsv are used.
CASE: a CFPackage of version 1.1 (CFDocument, CFItems, CFAssociations). The tree uses isChildOf; the
links from an objective to its content topics and competences use isRelatedTo.
"""
import argparse
import json
import sys
import uuid
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, SKOS

ROOT = Path(__file__).resolve().parent.parent
CORE = Namespace("https://w3id.org/v-edu/core/")
CEASN = Namespace("https://purl.org/ctdlasn/terms/")
COUNTRY = "https://w3id.org/v-edu/{}/"
LANG = "pt-BR"
DEFAULT_TIMESTAMP = "2026-12-01T00:00:00Z"  # CASE requires a last-change time; the norm has none
KINDS = {CORE.LearningObjective: "objective", CORE.Competence: "competence", CORE.Grouping: "grouping", CORE.ContentTopic: "topic"}
KIND_ORDER = {"competence": 0, "grouping": 1, "topic": 2, "objective": 3}


def load():
    g = Graph()
    for folder in sorted((ROOT / "ontology").iterdir()):
        if folder.is_dir() and folder.name != "mappings":
            for f in sorted(folder.glob("*.ttl")):
                g.parse(f, format="turtle")
    return g


def one(g, s, p, lang=None):
    values = [o for o in g.objects(s, p) if lang is None or getattr(o, "language", None) == lang]
    return values[0] if values else None


def label(g, node):
    return one(g, node, SKOS.prefLabel, LANG) or one(g, node, SKOS.prefLabel)


def closure(g, start, prop):
    """start plus everything linked to it, upwards, through prop."""
    seen, todo = set(start), list(start)
    while todo:
        for parent in g.objects(todo.pop(), prop):
            if parent not in seen:
                seen.add(parent)
                todo.append(parent)
    return seen


def descendants(g, start, prop):
    seen, todo = set(start), list(start)
    while todo:
        for child in g.subjects(prop, todo.pop()):
            if child not in seen:
                seen.add(child)
                todo.append(child)
    return seen


def select(g, framework_key, levels, subjects, codes):
    framework = next((s for s in g.subjects(CORE.lookupKey, Literal(framework_key)) if (s, RDF.type, CORE.Framework) in g), None)
    if framework is None:
        sys.exit(f"framework not found: {framework_key}")
    jurisdiction = one(g, framework, CORE.inJurisdiction)
    country = str(jurisdiction).rstrip("/").rsplit("/", 2)[-2]
    base = COUNTRY.format(country)

    def resolve(names, kind):
        nodes = set()
        for name in names:
            node = URIRef(f"{base}{kind}/{name}")
            if (node, None, None) not in g:
                sys.exit(f"unknown {kind}: {name}")
            nodes.add(node)
        return nodes

    level_set = descendants(g, resolve(levels, "level"), CORE.subLevelOf) if levels else None
    subject_set = descendants(g, resolve(subjects, "subject"), CORE.subSubjectOf) if subjects else None
    in_framework = lambda kind: {s for s in g.subjects(RDF.type, kind) if (s, SKOS.inScheme, framework) in g}
    objectives = set()
    for o in in_framework(CORE.LearningObjective):
        if level_set is not None and not (set(g.objects(o, CORE.appliesToLevel)) & level_set):
            continue
        if subject_set is not None and not (set(g.objects(o, CORE.inSubject)) & subject_set):
            continue
        if codes and not ({str(n) for n in g.objects(o, SKOS.notation)} & set(codes)):
            continue
        objectives.add(o)
    whole = not (levels or subjects or codes)
    if whole:
        groupings, topics, competences = (in_framework(k) for k in (CORE.Grouping, CORE.ContentTopic, CORE.Competence))
    else:
        topics = closure(g, {t for o in objectives for t in g.objects(o, CORE.addresses)}, CORE.subTopicOf)
        direct = {x for n in objectives | topics for x in g.objects(n, CORE.inGrouping)}
        groupings = closure(g, direct, CORE.subGroupingOf)
        competences = {c for o in objectives for c in g.objects(o, CORE.develops)}
    return framework, objectives, groupings, topics, competences


def describe(g, node):
    """A plain description of one node, independent of the target format."""
    kind = next(KINDS[t] for t in g.objects(node, RDF.type) if t in KINDS)
    code = next((str(n) for n in g.objects(node, SKOS.notation) if str(n.datatype).endswith("/bnccCode")), None)
    denomination = one(g, node, CORE.hasDenomination) or one(g, node, CORE.hasGroupingType)
    notes = []
    for note in sorted(g.objects(node, CORE.hasGuidance), key=lambda n: int(one(g, n, CORE.order))):
        notes += [str(x) for x in (one(g, note, CORE.explanation), one(g, note, CORE.examples)) if x]
    notes += [str(n) for n in g.objects(node, SKOS.note)]
    order = one(g, node, CORE.order)
    return {
        "iri": node, "id": str(node).rsplit("/", 1)[-1], "kind": kind, "code": code,
        "text": str(one(g, node, CORE.statement) or label(g, node)),
        "category": str(label(g, denomination)) if denomination else None,
        "levels": sorted(g.objects(node, CORE.appliesToLevel)),
        "subjects": sorted(g.objects(node, CORE.inSubject)),
        "order": int(order) if order is not None else None,
        "notes": notes,
    }


def parents(g, node, kind, groupings):
    """The nodes a node hangs from in the exported tree."""
    if kind == "grouping":
        return [p for p in g.objects(node, CORE.subGroupingOf) if p in groupings]
    if kind in ("objective", "topic"):
        own = [x for x in g.objects(node, CORE.inGrouping) if x in groupings]
        ancestors = {a for x in own for a in closure(g, {x}, CORE.subGroupingOf) - {x}}
        return sorted(x for x in own if x not in ancestors)  # the deepest groupings only
    return []


def build(g, framework, objectives, groupings, topics, competences):
    nodes = {n: describe(g, n) for n in objectives | groupings | topics | competences}
    ordered = sorted(nodes.values(), key=lambda d: (KIND_ORDER[d["kind"]], d["code"] or "", d["order"] if d["order"] is not None else 0, d["text"], d["id"]))
    tree = {d["iri"]: parents(g, d["iri"], d["kind"], groupings) for d in ordered}
    related = []
    for o in sorted(objectives):
        related += [(o, t, "addresses") for t in sorted(g.objects(o, CORE.addresses)) if t in topics]
        related += [(o, c, "develops") for c in sorted(g.objects(o, CORE.develops)) if c in competences]
    return ordered, tree, related


def to_ctdl_asn(g, framework, ordered, tree, related):
    out = Graph()
    out.bind("ceasn", CEASN)
    out.add((framework, RDF.type, CEASN.CompetencyFramework))
    out.add((framework, CEASN.name, Literal(str(one(g, framework, DCTERMS.title)), lang=LANG)))
    out.add((framework, CEASN.inLanguage, Literal(LANG)))
    for d in ordered:
        n = d["iri"]
        out.add((n, RDF.type, CEASN.Competency))
        out.add((n, CEASN.isPartOf, framework))
        out.add((n, CEASN.competencyText, Literal(d["text"], lang=LANG)))
        if d["code"]:
            out.add((n, CEASN.codedNotation, Literal(d["code"])))
        if d["category"]:
            out.add((n, CEASN.competencyCategory, Literal(d["category"], lang=LANG)))
        if d["order"] is not None:
            out.add((n, CEASN.listID, Literal(str(d["order"]))))
        for level in d["levels"]:
            out.add((n, CEASN.educationLevelType, level))
        for subject in d["subjects"]:
            out.add((n, CEASN.conceptTerm, subject))
        for note in d["notes"]:
            out.add((n, CEASN.comment, Literal(note, lang=LANG)))
        if tree[n]:
            for parent in tree[n]:
                out.add((n, CEASN.isChildOf, parent))
                out.add((parent, CEASN.hasChild, n))
        else:
            out.add((n, CEASN.isTopChildOf, framework))
            out.add((framework, CEASN.hasTopChild, n))
    left_out = {}
    for _, _, relation in related:
        left_out[relation] = left_out.get(relation, 0) + 1
    return out.serialize(format="turtle"), left_out


def link(d):
    return {"title": d["code"] or d["text"][:80], "identifier": d["id"], "uri": str(d["iri"])}


def to_case(g, framework, ordered, tree, related, creator, timestamp):
    names = lambda nodes: [str(label(g, n)) for n in nodes]
    fw_id = str(framework).rsplit("/", 1)[-1]
    title = str(one(g, framework, DCTERMS.title))
    document = {"identifier": fw_id, "uri": str(framework), "caseVersion": "1.1", "creator": creator, "title": title,
                "lastChangeDateTime": timestamp, "language": LANG}
    source = one(g, framework, CORE.extractedFrom)
    if source is not None and one(g, source, CORE.originalUrl) is not None:
        document["officialSourceURL"] = str(one(g, source, CORE.originalUrl))
    fw_link = {"title": title, "identifier": fw_id, "uri": str(framework)}
    by_iri = {d["iri"]: d for d in ordered}
    items = []
    for d in ordered:
        item = {"identifier": d["id"], "fullStatement": d["text"], "uri": str(d["iri"]), "lastChangeDateTime": timestamp, "language": LANG}
        if d["code"]:
            item["humanCodingScheme"] = d["code"]
        if d["category"]:
            item["CFItemType"] = d["category"]
        if d["order"] is not None:
            item["listEnumeration"] = str(d["order"])
        if d["levels"]:
            item["educationLevel"] = [str(level).rsplit("/", 1)[-1] for level in d["levels"]]
        if d["subjects"]:
            item["subject"] = names(d["subjects"])
        if d["notes"]:
            item["notes"] = "\n\n".join(d["notes"])
        items.append(item)

    associations = []

    def associate(origin, kind, destination, sequence=None):
        identifier = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{origin['uri']}|{kind}|{destination['uri']}"))
        a = {"identifier": identifier, "associationType": kind, "uri": f"urn:uuid:{identifier}",
             "originNodeURI": origin, "destinationNodeURI": destination, "lastChangeDateTime": timestamp}
        if sequence is not None:
            a["sequenceNumber"] = sequence
        associations.append(a)

    position = {}
    for d in ordered:
        for parent in tree[d["iri"]] or [None]:
            position[parent] = position.get(parent, 0) + 1
            associate(link(d), "isChildOf", link(by_iri[parent]) if parent is not None else fw_link, position[parent])
    for origin, destination, _ in related:
        associate(link(by_iri[origin]), "isRelatedTo", link(by_iri[destination]))
    package = {"CFDocument": document, "CFItems": items, "CFAssociations": associations}
    return json.dumps(package, ensure_ascii=False, indent=1) + "\n", {}


def main():
    ap = argparse.ArgumentParser(description="Export a framework, or a selection of it, to CTDL-ASN or CASE.")
    ap.add_argument("--format", required=True, choices=["ctdl-asn", "case"])
    ap.add_argument("--framework", required=True, help="lookup key of the framework, e.g. bncc-2018")
    ap.add_argument("--level", action="append", default=[])
    ap.add_argument("--subject", action="append", default=[])
    ap.add_argument("--code", action="append", default=[])
    ap.add_argument("--out", required=True)
    ap.add_argument("--creator", default=None, help="CASE: the body that created the framework (default: the jurisdiction)")
    ap.add_argument("--timestamp", default=DEFAULT_TIMESTAMP, help="CASE: lastChangeDateTime of every record")
    args = ap.parse_args()

    g = load()
    framework, objectives, groupings, topics, competences = select(g, args.framework, args.level, args.subject, args.code)
    if not objectives:
        sys.exit("the selection has no learning objective")
    ordered, tree, related = build(g, framework, objectives, groupings, topics, competences)
    if args.format == "ctdl-asn":
        text, left_out = to_ctdl_asn(g, framework, ordered, tree, related)
    else:
        creator = args.creator or str(label(g, one(g, framework, CORE.inJurisdiction)))
        text, left_out = to_case(g, framework, ordered, tree, related, creator, args.timestamp)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"{args.format}: {len(objectives)} objectives, {len(groupings)} groupings, {len(topics)} content topics, "
          f"{len(competences)} competences -> {out}")
    for relation, n in sorted(left_out.items()):
        print(f"left out, no counterpart in the target: {relation} ({n} links)")


if __name__ == "__main__":
    main()
