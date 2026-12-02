"""Consolidates the tables of the Currículo Paulista, Ensino Médio, into competences, groupings,
knowledge objects and skills.

Run from the repository root:  python -P tools/br_sp/consolidate_upper_secondary.py

Reads   data/br-sp/curriculo-paulista-em-2020-tables.json, data/br/bncc-2018.json
Writes  data/br-sp/curriculo-paulista-em-2020.json

Rules. Those of consolidate.py. Particular to this volume:

- A skill of Língua Portuguesa is printed once under each competence it develops. It is one item,
  with every competence, grouping and knowledge object of its rows; its text is that of the first.
- The type of a grouping is the header of its column (TYPES).
- A knowledge object belongs to the curriculum components named by the bold line above it
  (COMPONENTS); with no such line, to the area. A line naming several components gives all of them.
- A competence is linked to the one of the BNCC with the same number in the same area.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from consolidate import Names, same, slug  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-em-2020"
TABLES = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"
BNCC = ROOT / "data" / "br" / "bncc-2018.json"
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}.json"

# Header of the third column -> type of grouping.
TYPES = {"CAMPOS DE ATUAÇÃO SOCIAL": "campo_de_atuacao", "UNIDADES TEMÁTICAS": "unidade_tematica", "CATEGORIA": "categoria"}
SLUGS = {"campo_de_atuacao": "campo-de-atuacao", "unidade_tematica": "unidade-tematica", "categoria": "categoria"}
# Curriculum components as the document names them -> subject code. The first six are those of the
# Brazil layer; the others are of the São Paulo layer (ontology/br-sp/vocabularies.ttl).
COMPONENTS = {"Arte": "AR", "Educação Física": "EF", "Língua Portuguesa": "LP", "Língua Inglesa": "LI",
              "Geografia": "GE", "História": "HI", "Biologia": "BIO", "Física": "FIS", "Química": "QUI",
              "Filosofia": "FIL", "Sociologia": "SOC"}


def components(label):
    """The subject codes a bold line names: one component, or several joined by "/", "," or "e"."""
    names = [n.strip() for n in re.split(r"/|,|\se\s", label) if n.strip()]
    if not names or any(n not in COMPONENTS for n in names):
        sys.exit(f"unknown curriculum component: {label!r}")
    return [COMPONENTS[n] for n in names]


def main():
    tables = json.loads(TABLES.read_text(encoding="utf-8"))
    bncc = json.loads(BNCC.read_text(encoding="utf-8"))
    national = defaultdict(list)
    for g in bncc["groupings"]:
        if g["stage"] == "EM":
            national[(g["type"], same(g["name"]))].append(g["key"])
    national_competences = {(c["area"], c["number"]): c for c in bncc["specific_competences"] if c["stage"] == "EM"}

    competences = []
    for c in tables["competences"]:
        target = national_competences.get((c["area"], c["number"]))
        competences.append({"key": c["key"], "stage": "EM", "area": c["area"], "number": c["number"], "text": c["text"],
                            "pdf_page": c["pdf_page"],
                            "bncc": target and target["key"],
                            "text_compared": target and ("identical" if same(c["text"]) == same(target["text"]) else "reworded")})

    names = defaultdict(Names)
    for item in tables["items"]:
        if item["grouping"]:
            names[(item["area"], TYPES[item["grouping_header"]])].add(item["grouping"])

    groupings, topics, merged = {}, {}, {}
    differing = []
    for item in tables["items"]:
        area = item["area"]
        row_groupings = []
        if item["grouping"]:
            kind, identity = TYPES[item["grouping_header"]], same(item["grouping"])
            book = names[(area, kind)]
            key = f"{FRAMEWORK}/org/em-{area.lower()}/{SLUGS[kind]}/{slug(book.name(identity))}"
            found = national.get((kind, identity), [])
            groupings.setdefault(key, {"key": key, "type": kind, "stage": "EM", "subject": area, "name": book.name(identity),
                                       "other_forms": book.other_forms(identity), "parent": None, "note": None, "pdf_page": None,
                                       "bncc": found[0] if len(found) == 1 else None})
            row_groupings.append(key)
        addressed = []
        for obj in item["knowledge_objects"]:
            identity = same(obj["text"])
            topic = topics.setdefault((area, identity), {"stage": "EM", "area": area, "forms": Counter(), "subjects": [],
                                                         "groupings": []})
            topic["forms"][obj["text"]] += 1
            for subject in components(obj["component"]) if obj["component"] else [f"area-{area}"]:
                if subject not in topic["subjects"]:
                    topic["subjects"].append(subject)
            topic["groupings"] += [k for k in row_groupings if k not in topic["groupings"]]
            if (area, identity) not in addressed:
                addressed.append((area, identity))
        competence = f"{FRAMEWORK}/ce/em-{area.lower()}/{item['competence_number']}"
        if item["code"] not in merged:
            keep = ("key", "code", "base_code", "unfolding_letter", "type", "text", "stage", "years", "area", "subject",
                    "sequence", "pdf_page")
            merged[item["code"]] = dict({k: item[k] for k in keep}, pages=[], groupings=[], knowledge_objects=[],
                                        specific_competences=[])
        m = merged[item["code"]]
        if same(m["text"]) != same(item["text"]):
            differing.append({"code": item["code"], "pages": [m["pdf_page"], item["pdf_page"]]})
        m["pages"] += [p for p in item["pages"] if p not in m["pages"]]
        m["groupings"] += [k for k in row_groupings if k not in m["groupings"]]
        m["knowledge_objects"] += [t for t in addressed if t not in m["knowledge_objects"]]
        if competence not in m["specific_competences"]:
            m["specific_competences"].append(competence)

    for topic in topics.values():
        forms = topic["forms"]
        topic["text"] = max(forms, key=lambda f: (forms[f], f))
        topic["key"] = f"{FRAMEWORK}/oc/em-{topic['area'].lower()}/{slug(topic['text'])}"
    knowledge_objects = [{"key": t["key"], "stage": "EM", "area": t["area"], "subjects": t["subjects"], "text": t["text"],
                          "other_forms": sorted(set(t["forms"]) - {t["text"]}), "groupings": t["groupings"], "bncc": None}
                         for t in topics.values()]
    if len({k["key"] for k in knowledge_objects}) != len(knowledge_objects):
        sys.exit("two knowledge objects with the same key")
    objectives = list(merged.values())
    for o in objectives:
        o["knowledge_objects"] = [topics[t]["key"] for t in o["knowledge_objects"]]

    output = {
        "framework": FRAMEWORK,
        "title": tables["title"],
        "source": tables["source"],
        "complements": "curriculo-paulista-2019",
        "counts": {"objectives": len(objectives), "specific_competences": len(competences), "groupings": len(groupings),
                   "knowledge_objects": len(knowledge_objects),
                   "skills_under_more_than_one_competence": sum(1 for o in objectives if len(o["specific_competences"]) > 1),
                   "groupings_with_the_name_of_a_bncc_grouping": sum(1 for g in groupings.values() if g["bncc"]),
                   "competences_with_the_text_of_the_bncc": sum(1 for c in competences if c["text_compared"] == "identical")},
        "review": {
            "skills_printed_with_differing_texts": differing,
            "skills_without_grouping": [o["code"] for o in objectives if not o["groupings"]],
            "knowledge_objects_of_more_than_one_component": [k["text"] for k in knowledge_objects if len(k["subjects"]) > 1],
        },
        "specific_competences": competences,
        "groupings": sorted(groupings.values(), key=lambda g: g["key"]),
        "knowledge_objects": sorted(knowledge_objects, key=lambda k: k["key"]),
        "objectives": objectives,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(" | ".join(f"{k}: {len(v)}" for k, v in output["review"].items()))


if __name__ == "__main__":
    main()
