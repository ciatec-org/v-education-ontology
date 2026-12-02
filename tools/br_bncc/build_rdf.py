"""Builds the RDF of the Brazil layer from the extracted BNCC data.

Run from the repository root:  python -P tools/br_bncc/build_rdf.py

Reads   data/br/bncc-2018.json, data/br/bncc-computacao-2022.json, data/br/normative-acts.json
        ontology/br/vocabularies.ttl (levels, subjects, grouping types, denominations)
        ontology/br/id-registry.tsv  (source key -> UUID)
Writes  ontology/br/bncc-2018.ttl, ontology/br/bncc-computacao-2022.ttl, ontology/br/acts.ttl

Identifiers (ADR-0004, ADR-0005): every item gets a UUID once. The registry maps the item's
source key to its UUID. A key already in the registry is never given a new UUID; a new key is
added. Only the norm is loaded: no curation.
"""
import json
import sys
import uuid
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, SKOS, XSD

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "br"
OUT = ROOT / "ontology" / "br"
REGISTRY = OUT / "id-registry.tsv"

CORE = Namespace("https://w3id.org/v-edu/core/")
BR = Namespace("https://w3id.org/v-edu/br/")
LEVEL = Namespace("https://w3id.org/v-edu/br/level/")
SUBJECT = Namespace("https://w3id.org/v-edu/br/subject/")
GROUPING_TYPE = Namespace("https://w3id.org/v-edu/br/grouping-type/")
DENOMINATION = Namespace("https://w3id.org/v-edu/br/denomination/")
LANG = "pt-BR"

COMPONENTS = {"LP", "AR", "EF", "LI", "MA", "CI", "GE", "HI", "ER", "CO"}
AREAS = {"LGG", "MAT", "CNT", "CHS", "ER"}
GROUPING_TYPES = {
    "unidade_tematica": "thematic-unit", "eixo": "axis", "campo_de_atuacao": "field-of-activity",
    "pratica_de_linguagem": "language-practice", "campo_de_experiencias": "field-of-experience",
    "praticas": "practices", "enunciado_geral": "general-statement",
}
OBJECTIVE_DENOMINATIONS = {"habilidade": "skill", "objetivo_de_aprendizagem": "learning-and-development-objective"}
COMPETENCE_DENOMINATIONS = {None: "specific-competence", "competencia": "specific-competence", "premissa": "premise"}
ESTABLISHING_RELATIONS = {"institui", "define_normas"}  # the act's own verb; other links are not loaded


class Registry:
    """Source key -> UUID. Existing rows are never changed; new keys are appended."""

    def __init__(self, path):
        self.path = path
        self.ids = {}
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines()[1:]:
                key, value = line.split("\t")
                self.ids[key] = value
        self.minted = 0

    def iri(self, key):
        if key not in self.ids:
            self.ids[key] = str(uuid.uuid4())
            self.minted += 1
        return BR[self.ids[key]]

    def save(self):
        if len(set(self.ids.values())) != len(self.ids):
            sys.exit("registry: the same UUID is assigned to two keys")
        rows = "".join(f"{key}\t{self.ids[key]}\n" for key in sorted(self.ids))
        self.path.write_text("key\tuuid\n" + rows, encoding="utf-8", newline="\n")


def subject_iri(stage, area, subject, framework):
    """The subject an item belongs to: the component when there is one, else the area.

    In Educação Infantil of the BNCC the code names a field of experience, which is a grouping.
    """
    if stage == "EI" and subject != "CO":
        return None
    if subject:
        if subject not in COMPONENTS:
            sys.exit(f"{framework}: unknown subject code {subject}")
        return SUBJECT[subject]
    if area:
        if area not in AREAS:
            sys.exit(f"{framework}: unknown area code {area}")
        return SUBJECT[f"area-{area}"]
    return None


def level_iris(item):
    stage = item["stage"]
    if stage == "EF":
        return [LEVEL[f"EF-{year}"] for year in item["years"]]
    if stage == "EI":
        return [LEVEL[f"EI-{item['age_group']}"]]
    return [LEVEL["EM"]]


def text(value):
    return Literal(value, lang=LANG)


def source_document(g, reg, source):
    name = source["file"].rsplit("/", 1)[-1]
    doc = reg.iri(f"source/{name}")
    g.add((doc, RDF.type, CORE.SourceDocument))
    g.add((doc, DCTERMS.title, Literal(name)))
    g.add((doc, CORE.sha256, Literal(source["sha256"])))
    g.add((doc, CORE.originalUrl, Literal(source["url"], datatype=XSD.anyURI)))
    return doc


def new_graph():
    g = Graph()
    for prefix, ns in (("v-edu", CORE), ("br", BR), ("brl", LEVEL), ("brs", SUBJECT), ("brg", GROUPING_TYPE),
                       ("brd", DENOMINATION), ("skos", SKOS), ("dcterms", DCTERMS)):
        g.bind(prefix, ns)
    return g


def build_framework(data, reg):
    g = new_graph()
    key = data["framework"]
    fw = reg.iri(key)
    doc = source_document(g, reg, data["source"])
    g.add((fw, RDF.type, CORE.Framework))
    g.add((fw, DCTERMS.title, text(data["title"])))
    g.add((fw, CORE.lookupKey, Literal(key)))
    g.add((fw, CORE.inJurisdiction, BR.jurisdiction))
    g.add((fw, CORE.extractedFrom, doc))
    if data.get("complements"):
        g.add((fw, CORE.complements, reg.iri(data["complements"])))
    for link in data["acts"]:
        if link["relation"] in ESTABLISHING_RELATIONS:
            g.add((fw, CORE.establishedBy, reg.iri(link["act"])))

    def common(node, item, page_key="pdf_page"):
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(item["key"])))
        g.add((node, CORE.extractedFrom, doc))
        if item.get(page_key) is not None:
            g.add((node, CORE.sourcePage, Literal(int(item[page_key]))))

    for c in data["general_competences"]:
        node = reg.iri(c["key"])
        g.add((node, RDF.type, CORE.Competence))
        common(node, c)
        g.add((node, CORE.statement, text(c["text"])))
        g.add((node, CORE.order, Literal(c["number"])))
        g.add((node, CORE.hasDenomination, DENOMINATION["general-competence"]))

    for c in data["specific_competences"]:
        node = reg.iri(c["key"])
        g.add((node, RDF.type, CORE.Competence))
        common(node, c)
        g.add((node, CORE.statement, text(c["text"])))
        g.add((node, CORE.order, Literal(c["number"])))
        g.add((node, CORE.hasDenomination, DENOMINATION[COMPETENCE_DENOMINATIONS[c.get("denomination")]]))
        g.add((node, CORE.appliesToLevel, LEVEL[c["stage"]]))
        s = subject_iri(c["stage"], c["area"], c["subject"], key)
        if s:
            g.add((node, CORE.inSubject, s))

    for x in data["groupings"]:
        node = reg.iri(x["key"])
        g.add((node, RDF.type, CORE.Grouping))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.lookupKey, Literal(x["key"])))
        g.add((node, SKOS.prefLabel, text(x["name"])))
        g.add((node, CORE.hasGroupingType, GROUPING_TYPE[GROUPING_TYPES[x["type"]]]))
        g.add((node, CORE.appliesToLevel, LEVEL[x["stage"]]))
        s = subject_iri(x["stage"], x["subject"] if x["subject"] in AREAS - COMPONENTS else None,
                        x["subject"] if x["subject"] in COMPONENTS else None, key)
        if s:
            g.add((node, CORE.inSubject, s))
        if x["parent"]:
            g.add((node, CORE.subGroupingOf, reg.iri(x["parent"])))

    for x in data["knowledge_objects"]:
        node = reg.iri(x["key"])
        g.add((node, RDF.type, CORE.ContentTopic))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.lookupKey, Literal(x["key"])))
        g.add((node, SKOS.prefLabel, text(x["text"])))
        g.add((node, CORE.inSubject, SUBJECT[x["subject"]]))
        g.add((node, CORE.hasDenomination, DENOMINATION["knowledge-object"]))
        for grouping in x["groupings"]:
            g.add((node, CORE.inGrouping, reg.iri(grouping)))
        if x.get("parent"):
            g.add((node, CORE.subTopicOf, reg.iri(x["parent"])))

    for o in data["objectives"]:
        node = reg.iri(o["key"])
        g.add((node, RDF.type, CORE.LearningObjective))
        common(node, o)
        g.add((node, SKOS.notation, Literal(o["code"], datatype=BR.bnccCode)))
        if o.get("printed_code"):
            g.add((node, SKOS.notation, Literal(o["printed_code"], datatype=BR.bnccPrintedCode)))
        g.add((node, CORE.statement, text(o["text"])))
        g.add((node, CORE.order, Literal(o["sequence"])))
        g.add((node, CORE.hasDenomination, DENOMINATION[OBJECTIVE_DENOMINATIONS[o["type"]]]))
        for level in level_iris(o):
            g.add((node, CORE.appliesToLevel, level))
        s = subject_iri(o["stage"], o["area"], o["subject"], key)
        if s:
            g.add((node, CORE.inSubject, s))
        for grouping in o["groupings"]:
            g.add((node, CORE.inGrouping, reg.iri(grouping)))
        for topic in o["knowledge_objects"]:
            g.add((node, CORE.addresses, reg.iri(topic)))
        for competence in o["specific_competences"]:
            g.add((node, CORE.develops, reg.iri(competence)))
        if o.get("note"):
            g.add((node, SKOS.note, text(o["note"])))
        for n, note in enumerate(o.get("guidance_notes") or [], start=1):
            gn = reg.iri(f"{o['key']}/guidance/{n}")
            g.add((node, CORE.hasGuidance, gn))
            g.add((gn, RDF.type, CORE.GuidanceNote))
            g.add((gn, CORE.order, Literal(n)))
            g.add((gn, CORE.extractedFrom, doc))
            g.add((gn, CORE.sourcePage, Literal(int(note["pdf_page"]))))
            if note["explanation"]:
                g.add((gn, CORE.explanation, text(note["explanation"])))
            if note["examples"]:
                g.add((gn, CORE.examples, text(note["examples"])))
    return g


def build_acts(acts, frameworks, reg):
    g = new_graph()
    for act in acts["acts"]:
        node = reg.iri(act["key"])
        g.add((node, RDF.type, CORE.LegalAct))
        g.add((node, DCTERMS.title, text(act["title"])))
        g.add((node, DCTERMS.identifier, Literal(act["identifier"])))
        g.add((node, CORE.lookupKey, Literal(act["key"])))
        g.add((node, DCTERMS.description, text(act["summary"])))
        g.add((node, DCTERMS.date, Literal(act["act_date"], datatype=XSD.date)))
        g.add((node, CORE.originalUrl, Literal(act["source"]["url"], datatype=XSD.anyURI)))
        g.add((node, CORE.extractedFrom, source_document(g, reg, act["source"])))
    for data in frameworks:
        for link in data["acts"]:
            if link["relation"] in ESTABLISHING_RELATIONS:
                for stage in link["stages"]:
                    g.add((reg.iri(link["act"]), CORE.coversLevel, LEVEL[stage]))
    return g


def write(g, name):
    path = OUT / name
    path.write_text(g.serialize(format="turtle"), encoding="utf-8", newline="\n")
    return len(g)


def main():
    reg = Registry(REGISTRY)
    known = len(reg.ids)
    frameworks = [json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
                  for name in ("bncc-2018", "bncc-computacao-2022")]
    acts = json.loads((DATA / "normative-acts.json").read_text(encoding="utf-8"))
    sizes = {}
    for data in frameworks:
        sizes[data["framework"]] = write(build_framework(data, reg), f"{data['framework']}.ttl")
    sizes["acts"] = write(build_acts(acts, frameworks, reg), "acts.ttl")
    reg.save()
    print(f"triples: {sizes} | registry: {known} known, {reg.minted} minted, {len(reg.ids)} total")


if __name__ == "__main__":
    main()
