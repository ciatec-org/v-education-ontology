"""Builds the RDF of the São Paulo layer from the extracted Currículo Paulista and its links.

Run from the repository root:  python -P tools/br_sp/build_rdf.py

Reads   data/br-sp/<framework>.json and data/br-sp/<framework>-links.json, for each framework
        data/br-sp/<framework>-itineraries.json and -itinerary-links.json, where they exist
        ontology/br/id-registry.tsv      (to point at the items of the BNCC)
        ontology/br-sp/id-registry.tsv   (source key -> UUID; a key is never given a new UUID)
Writes  ontology/br-sp/<framework>.ttl

Each objective, competence, grouping and knowledge object is its own item (ADR-0009, ADR-0010).
Levels, subjects, grouping types and denominations are those of the Brazil layer, plus the few of
ontology/br-sp/vocabularies.ttl. Only the norm is loaded: the links to the BNCC follow the rule the
document states for its codes and, for the other items, the equality of names or numbers.
"""
import json
import sys
import uuid
from pathlib import Path

from rdflib import Graph, Literal, Namespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from consolidate import same, slug  # noqa: E402
from rdflib.namespace import DCTERMS, RDF, SKOS, XSD

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "br-sp"
OUT = ROOT / "ontology" / "br-sp"
FRAMEWORKS = ("curriculo-paulista-2019", "curriculo-paulista-em-2020", "curriculo-paulista-digital-2025")
DERIVED_FROM = "bncc-2018"
ITINERARIES = "referenciais-itinerarios-2018"

CORE = Namespace("https://w3id.org/v-edu/core/")
BR = Namespace("https://w3id.org/v-edu/br/")
SP = Namespace("https://w3id.org/v-edu/br-sp/")
LEVEL = Namespace("https://w3id.org/v-edu/br/level/")
SUBJECT = Namespace("https://w3id.org/v-edu/br/subject/")
SP_SUBJECT = Namespace("https://w3id.org/v-edu/br-sp/subject/")
DENOMINATION = Namespace("https://w3id.org/v-edu/br/denomination/")
GROUPING_TYPE = Namespace("https://w3id.org/v-edu/br/grouping-type/")
SP_GROUPING_TYPE = Namespace("https://w3id.org/v-edu/br-sp/grouping-type/")
GROUPING_TYPES = {"unidade_tematica": GROUPING_TYPE["thematic-unit"], "eixo": GROUPING_TYPE["axis"],
                  "campo_de_atuacao": GROUPING_TYPE["field-of-activity"],
                  "pratica_de_linguagem": GROUPING_TYPE["language-practice"],
                  "campo_de_experiencias": GROUPING_TYPE["field-of-experience"],
                  "enunciado_geral": GROUPING_TYPE["general-statement"],
                  "categoria": SP_GROUPING_TYPE["category"]}
SP_SUBJECTS = {"BIO", "FIS", "QUI", "FIL", "SOC"}  # ontology/br-sp/vocabularies.ttl
AREAS = {"LGG", "MAT", "CNT", "CHS"}
LANG = "pt-BR"
DENOMINATIONS = {"habilidade": "skill", "objetivo_de_aprendizagem": "learning-and-development-objective"}


def read_registry(path):
    ids = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            key, value = line.split("\t")
            ids[key] = value
    return ids


def subject(code):
    """The subject of a code: a component of the Brazil layer, one of this layer, or an area."""
    if code in SP_SUBJECTS:
        return SP_SUBJECT[code]
    if code.startswith("area-"):
        return SUBJECT[code]
    if code in AREAS:
        return SUBJECT[f"area-{code}"]
    return SUBJECT[code]


def relations(link):
    """The relations of ADR-0009 that hold for one link."""
    how, text = link["by_code"], link["text"]
    if how == "same_code":
        return [CORE.restates if text == "identical" else CORE.adapts]
    if how == "unfolded":
        return [CORE.unfolds]
    if how == "year_of_block":
        return [CORE.specifiesForLevel]
    if how == "unfolded_and_year_of_block":
        return [CORE.unfolds, CORE.specifiesForLevel]
    return []


def national_axes_by_name():
    """The structuring axes of the national references for the itineraries: name, compared as names are -> key."""
    data = json.loads((ROOT / "data" / "br" / f"{ITINERARIES}.json").read_text(encoding="utf-8"))
    return {same(name): f"{ITINERARIES}/org/em/eixo-estruturante/{slug(name)}" for name in data["axes"]}


def build(framework, ids, national):
    national_axes = national_axes_by_name()
    data = json.loads((DATA / f"{framework}.json").read_text(encoding="utf-8"))
    links = {l["objective"]: l for l in json.loads((DATA / f"{framework}-links.json").read_text(encoding="utf-8"))["links"]}

    def iri(key):
        if key not in ids:
            ids[key] = str(uuid.uuid4())
        return SP[ids[key]]

    g = Graph()
    for prefix, ns in (("v-edu", CORE), ("br", BR), ("br-sp", SP), ("brl", LEVEL), ("brs", SUBJECT), ("br-sps", SP_SUBJECT),
                       ("brd", DENOMINATION), ("brg", GROUPING_TYPE), ("br-spg", SP_GROUPING_TYPE), ("skos", SKOS),
                       ("dcterms", DCTERMS)):
        g.bind(prefix, ns)

    name = data["source"]["file"].rsplit("/", 1)[-1]
    doc = iri(f"source/{name}")
    g.add((doc, RDF.type, CORE.SourceDocument))
    g.add((doc, DCTERMS.title, Literal(name)))
    g.add((doc, CORE.sha256, Literal(data["source"]["sha256"])))
    g.add((doc, CORE.originalUrl, Literal(data["source"]["url"], datatype=XSD.anyURI)))

    fw = iri(framework)
    g.add((fw, RDF.type, CORE.Framework))
    g.add((fw, DCTERMS.title, Literal(data["title"], lang=LANG)))
    g.add((fw, CORE.lookupKey, Literal(framework)))
    g.add((fw, CORE.inJurisdiction, SP.jurisdiction))
    g.add((fw, CORE.derivedFrom, BR[national[data.get("derived_from", DERIVED_FROM)]]))
    g.add((fw, CORE.extractedFrom, doc))
    if data.get("complements"):
        g.add((fw, CORE.complements, iri(data["complements"])))

    def based_on(node, key, relation=None):
        if key:
            if key not in national:
                sys.exit(f"{key} is not in the registry of the Brazil layer")
            g.add((node, CORE.basedOn, BR[national[key]]))
            if relation:
                g.add((node, relation, BR[national[key]]))

    for c in data.get("specific_competences", []):
        node = iri(c["key"])
        g.add((node, RDF.type, CORE.Competence))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(c["key"])))
        g.add((node, CORE.statement, Literal(c["text"], lang=LANG)))
        g.add((node, CORE.order, Literal(c["number"])))
        g.add((node, CORE.hasDenomination, DENOMINATION["specific-competence"]))
        g.add((node, CORE.appliesToLevel, LEVEL[c["stage"]]))
        g.add((node, CORE.inSubject, subject(c["area"])))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.sourcePage, Literal(c["pdf_page"])))
        based_on(node, c["bncc"], CORE.restates if c["text_compared"] == "identical" else CORE.adapts)

    for x in data["groupings"]:
        node = iri(x["key"])
        g.add((node, RDF.type, CORE.Grouping))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(x["key"])))
        g.add((node, SKOS.prefLabel, Literal(x["name"], lang=LANG)))
        for form in x["other_forms"]:
            g.add((node, SKOS.altLabel, Literal(form, lang=LANG)))
        g.add((node, CORE.hasGroupingType, GROUPING_TYPES[x["type"]]))
        g.add((node, CORE.appliesToLevel, LEVEL[x["stage"]]))
        g.add((node, CORE.extractedFrom, doc))
        if x["stage"] != "EI" or x["subject"] == "CO":   # in Educação Infantil the code names a field of experience
            g.add((node, CORE.inSubject, subject(x["subject"])))
        if x["parent"]:
            g.add((node, CORE.subGroupingOf, iri(x["parent"])))
        if x["note"]:
            g.add((node, SKOS.note, Literal(x["note"], lang=LANG)))
        if x["pdf_page"]:
            g.add((node, CORE.sourcePage, Literal(x["pdf_page"])))
        based_on(node, x["bncc"])

    for x in data["knowledge_objects"]:
        node = iri(x["key"])
        g.add((node, RDF.type, CORE.ContentTopic))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(x["key"])))
        g.add((node, SKOS.prefLabel, Literal(x["text"], lang=LANG)))
        for form in x["other_forms"]:
            g.add((node, SKOS.altLabel, Literal(form, lang=LANG)))
        for code in x.get("subjects") or [x["subject"]]:
            g.add((node, CORE.inSubject, subject(code)))
        g.add((node, CORE.hasDenomination, DENOMINATION["knowledge-object"]))
        g.add((node, CORE.extractedFrom, doc))
        for grouping in x["groupings"]:
            g.add((node, CORE.inGrouping, iri(grouping)))
        if x.get("parent"):
            g.add((node, CORE.subTopicOf, iri(x["parent"])))
        based_on(node, x["bncc"])

    for item in data["objectives"]:
        node = iri(item["key"])
        g.add((node, RDF.type, CORE.LearningObjective))
        g.add((node, SKOS.inScheme, fw))
        g.add((node, CORE.lookupKey, Literal(item["key"])))
        g.add((node, SKOS.notation, Literal(item["code"], datatype=SP.curriculoPaulistaCode)))
        if item.get("printed_code"):
            g.add((node, SKOS.notation, Literal(item["printed_code"], datatype=SP.curriculoPaulistaPrintedCode)))
        g.add((node, CORE.statement, Literal(item["text"], lang=LANG)))
        g.add((node, CORE.order, Literal(item["sequence"])))
        g.add((node, CORE.sourcePage, Literal(item["pdf_page"])))
        g.add((node, CORE.extractedFrom, doc))
        g.add((node, CORE.hasDenomination, DENOMINATION[DENOMINATIONS[item["type"]]]))
        if item["stage"] == "EI":
            g.add((node, CORE.appliesToLevel, LEVEL[f"EI-{item['age_group']}"]))
            if item["subject"] == "CO":
                g.add((node, CORE.inSubject, subject("CO")))
        elif item["stage"] == "EF":
            for year in item["years"]:
                g.add((node, CORE.appliesToLevel, LEVEL[f"EF-{year}"]))
            g.add((node, CORE.inSubject, subject(item["subject"])))
        else:
            g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
            g.add((node, CORE.inSubject, subject(item["subject"] or item["area"])))
        for grouping in item["groupings"]:
            g.add((node, CORE.inGrouping, iri(grouping)))
        for topic in item["knowledge_objects"]:
            g.add((node, CORE.addresses, iri(topic)))
        for competence in item.get("specific_competences", []):
            g.add((node, CORE.develops, iri(competence)))
        for other in item.get("related", []):      # skills the document suggests working together with this one
            g.add((node, SKOS.related, iri(other)))
        guidance = item.get("guidance") or {}
        if guidance:
            note = iri(f"{item['key']}/guidance/1")
            g.add((node, CORE.hasGuidance, note))
            g.add((note, RDF.type, CORE.GuidanceNote))
            g.add((note, CORE.order, Literal(1)))
            g.add((note, CORE.extractedFrom, doc))
            g.add((note, CORE.sourcePage, Literal(item["pdf_page"])))
            explanation = guidance.get("explanation") or guidance.get("descriptors")
            if explanation:
                g.add((note, CORE.explanation, Literal(explanation, lang=LANG)))
            if guidance.get("examples"):
                g.add((note, CORE.examples, Literal(guidance["examples"], lang=LANG)))
        link = links[item["key"]]
        if link["bncc"]:
            if link["bncc"] not in national:
                sys.exit(f"{item['code']}: {link['bncc']} is not in the registry of the Brazil layer")
            target = BR[national[link["bncc"]]]
            g.add((node, CORE.basedOn, target))
            for relation in relations(link):
                g.add((node, relation, target))

    itineraries = DATA / f"{framework}-itineraries.json"
    if itineraries.exists():
        # skills of the formative itineraries: the act of the country layer is a second origin
        targets = {l["objective"]: l for l in json.loads((DATA / f"{framework}-itinerary-links.json").read_text(encoding="utf-8"))["links"]}
        g.add((fw, CORE.derivedFrom, BR[national[ITINERARIES]]))
        itinerary_data = json.loads(itineraries.read_text(encoding="utf-8"))
        printed = itinerary_data["items"]
        axes = {}
        for name, other_forms in sorted(itinerary_data["axes"].items()):   # the structuring axes, as this document names them
            key = f"{framework}/org/em/eixo-estruturante/{slug(name)}"
            axis = axes[name] = iri(key)
            g.add((axis, RDF.type, CORE.Grouping))
            g.add((axis, SKOS.inScheme, fw))
            g.add((axis, CORE.lookupKey, Literal(key)))
            g.add((axis, SKOS.prefLabel, Literal(name, lang=LANG)))
            for form in other_forms:
                g.add((axis, SKOS.altLabel, Literal(form, lang=LANG)))
            g.add((axis, CORE.hasGroupingType, GROUPING_TYPE["structuring-axis"]))
            g.add((axis, CORE.appliesToLevel, LEVEL["EM"]))
            g.add((axis, CORE.extractedFrom, doc))
            based_on(axis, national_axes.get(same(name)))
        for item in printed:
            node = iri(item["key"])
            g.add((node, CORE.inGrouping, axes[item["axis"]]))
            g.add((node, RDF.type, CORE.LearningObjective))
            g.add((node, SKOS.inScheme, fw))
            g.add((node, CORE.lookupKey, Literal(item["key"])))
            g.add((node, SKOS.notation, Literal(item["code"], datatype=SP.curriculoPaulistaCode)))
            g.add((node, CORE.statement, Literal(item["text"], lang=LANG)))
            g.add((node, CORE.order, Literal(item["sequence"])))
            g.add((node, CORE.sourcePage, Literal(item["pdf_page"])))
            g.add((node, CORE.extractedFrom, doc))
            g.add((node, CORE.hasDenomination, DENOMINATION["skill"]))
            g.add((node, CORE.appliesToLevel, LEVEL["EM"]))
            if item["scope"] in AREAS:
                g.add((node, CORE.inSubject, subject(item["scope"])))
            link = targets[item["key"]]
            based_on(node, link["target"], CORE.restates if link["text"] == "identical" else CORE.adapts)

    (OUT / f"{framework}.ttl").write_text(g.serialize(format="turtle"), encoding="utf-8", newline="\n")
    return len(g)


def main():
    national = read_registry(ROOT / "ontology" / "br" / "id-registry.tsv")
    registry_path = OUT / "id-registry.tsv"
    ids = read_registry(registry_path)
    known = len(ids)
    sizes = {framework: build(framework, ids, national) for framework in FRAMEWORKS}
    if len(set(ids.values())) != len(ids):
        sys.exit("registry: the same UUID is assigned to two keys")
    registry_path.write_text("key\tuuid\n" + "".join(f"{k}\t{ids[k]}\n" for k in sorted(ids)), encoding="utf-8", newline="\n")
    print(f"triples: {sizes} | registry: {known} known, {len(ids) - known} minted, {len(ids)} total")


if __name__ == "__main__":
    main()
