"""Builds the RDF of the two national documents on the formative itineraries of Ensino Médio:
the references of Portaria MEC nº 1.432/2018 and the parameters of Resolução CNE/CEB nº 4/2025.

Run from the repository root:  python -P tools/br_itineraries/build_rdf.py

Reads   data/br/referenciais-itinerarios-2018.json, data/br/parametros-itinerarios-2025.json
        ontology/br/id-registry.tsv  (source key -> UUID; a key is never given a new UUID)
Writes  ontology/br/referenciais-itinerarios-2018.ttl, ontology/br/parametros-itinerarios-2025.ttl

The act states its skills in two tables, by structuring axis. It relates the skills of Table 1 to
the general competences of the BNCC as a whole, not one by one, so the link to the BNCC is the one
between the two frameworks: this one complements the BNCC. Only the norm is loaded.

The resolution of 2025 states common competences and, for each area, specific learning objectives
with the skills that show them. It gives no codes, so its items have no notation. No act read
states that it replaces the references of 2018, so no such link is loaded (ADR-0013).
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

from rdflib import Graph, Literal
from rdflib.namespace import DCTERMS, RDF, SKOS, XSD

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "br_bncc"))
from build_rdf import BR, CORE, DENOMINATION, GROUPING_TYPE, LANG, LEVEL, REGISTRY, SUBJECT, Registry, new_graph  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "referenciais-itinerarios-2018"
DATA = ROOT / "data" / "br" / f"{FRAMEWORK}.json"
OUT = ROOT / "ontology" / "br" / f"{FRAMEWORK}.ttl"


def slug(text):
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def text(value):
    return Literal(value, lang=LANG)


def opening(g, reg, data):
    """The source document, the act and the framework. Returns (framework, document)."""
    name = data["source"]["file"].rsplit("/", 1)[-1]
    doc = reg.iri(f"source/{name}")
    g.add((doc, RDF.type, CORE.SourceDocument))
    g.add((doc, DCTERMS.title, Literal(name)))
    g.add((doc, CORE.sha256, Literal(data["source"]["sha256"])))
    g.add((doc, CORE.originalUrl, Literal(data["source"]["url"], datatype=XSD.anyURI)))

    act = data["act"]
    act_node = reg.iri(act["key"])
    g.add((act_node, RDF.type, CORE.LegalAct))
    g.add((act_node, DCTERMS.title, text(act["title"])))
    g.add((act_node, DCTERMS.identifier, Literal(act["identifier"])))
    g.add((act_node, CORE.lookupKey, Literal(act["key"])))
    g.add((act_node, DCTERMS.description, text(act["summary"])))
    g.add((act_node, DCTERMS.date, Literal(act["act_date"], datatype=XSD.date)))
    g.add((act_node, CORE.originalUrl, Literal(data["source"]["url"], datatype=XSD.anyURI)))
    g.add((act_node, CORE.extractedFrom, doc))
    g.add((act_node, CORE.coversLevel, LEVEL["EM"]))

    fw = reg.iri(data["framework"])
    g.add((fw, RDF.type, CORE.Framework))
    g.add((fw, DCTERMS.title, text(data["title"])))
    g.add((fw, CORE.lookupKey, Literal(data["framework"])))
    g.add((fw, CORE.inJurisdiction, BR.jurisdiction))
    g.add((fw, CORE.extractedFrom, doc))
    g.add((fw, CORE.complements, reg.iri(data["complements"])))
    g.add((fw, CORE.establishedBy, act_node))
    return fw, doc


def build_2025(reg):
    data = json.loads((ROOT / "data" / "br" / "parametros-itinerarios-2025.json").read_text(encoding="utf-8"))
    g = new_graph()
    fw, doc = opening(g, reg, data)
    for c in data["competences"]:
        node = reg.iri(c["key"])
        g.add((node, RDF.type, CORE.Competence))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(c["key"])))
        g.add((node, CORE.statement, text(c["text"])))
        g.add((node, CORE.order, Literal(c["number"])))
        g.add((node, CORE.sourcePage, Literal(c["pdf_page"])))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
        g.add((node, CORE.hasDenomination,
               DENOMINATION["specific-learning-objective" if c["area"] else "common-competence"]))
        if c["area"]:
            g.add((node, CORE.inSubject, SUBJECT[f"area-{c['area']}"]))
    for o in data["objectives"]:
        node = reg.iri(o["key"])
        g.add((node, RDF.type, CORE.LearningObjective))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(o["key"])))
        g.add((node, CORE.statement, text(o["text"])))
        g.add((node, CORE.order, Literal(o["sequence"])))
        g.add((node, CORE.sourcePage, Literal(o["pdf_page"])))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.hasDenomination, DENOMINATION["skill"]))
        g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
        g.add((node, CORE.inSubject, SUBJECT[f"area-{o['area']}"]))
        g.add((node, CORE.develops, reg.iri(o["competence"])))
    (ROOT / "ontology" / "br" / "parametros-itinerarios-2025.ttl").write_text(g.serialize(format="turtle"), encoding="utf-8", newline="\n")
    return len(g)


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    reg = Registry(REGISTRY)
    known = len(reg.ids)
    g = new_graph()
    fw, doc = opening(g, reg, data)

    def grouping(kind, type_iri, label, area=None):
        key = f"{FRAMEWORK}/org/em/{kind}/{slug(label)}"
        node = reg.iri(key)
        g.add((node, RDF.type, CORE.Grouping))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(key)))
        g.add((node, SKOS.prefLabel, text(label)))
        g.add((node, CORE.hasGroupingType, type_iri))
        g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
        g.add((node, CORE.extractedFrom, doc))
        if area:
            g.add((node, CORE.inSubject, SUBJECT[f"area-{area}"]))
        return node

    axes = {a: grouping("eixo-estruturante", GROUPING_TYPE["structuring-axis"], a) for a in data["axes"]}
    itineraries = {s: grouping("itinerario-formativo", GROUPING_TYPE["formative-itinerary"], label,
                               s if s != "FTP" else None) for s, label in data["itineraries"].items()}

    for o in data["objectives"]:
        node = reg.iri(o["key"])
        g.add((node, RDF.type, CORE.LearningObjective))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(o["key"])))
        g.add((node, SKOS.notation, Literal(o["code"], datatype=BR.itineraryCode)))
        g.add((node, CORE.statement, text(o["text"])))
        g.add((node, CORE.order, Literal(o["sequence"])))
        g.add((node, CORE.sourcePage, Literal(o["pdf_page"])))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.hasDenomination, DENOMINATION["skill"]))
        g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
        g.add((node, CORE.inGrouping, axes[o["axis"]]))
        if o["scope"] in itineraries:
            g.add((node, CORE.inGrouping, itineraries[o["scope"]]))
        if o["area"]:
            g.add((node, CORE.inSubject, SUBJECT[f"area-{o['area']}"]))
        if o["heading"]:
            g.add((node, SKOS.note, text(o["heading"])))

    second = build_2025(reg)
    reg.save()
    OUT.write_text(g.serialize(format="turtle"), encoding="utf-8", newline="\n")
    print(f"triples: {len(g)} and {second} | registry: {known} known, {reg.minted} minted, {len(reg.ids)} total")


if __name__ == "__main__":
    main()
