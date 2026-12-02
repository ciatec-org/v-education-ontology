"""Consolidates the organisers of "Educação Digital e Midiática: complemento ao Currículo Paulista".

Run from the repository root:  python -P tools/br_sp/consolidate_digital.py

Reads   data/br-sp/curriculo-paulista-digital-2025-tables.json, data/br/bncc-computacao-2022.json,
        data/br-sp/curriculo-paulista-2019.json
Writes  data/br-sp/curriculo-paulista-digital-2025.json

Rules. Those of consolidate.py. Particular to this document:

- The axes of Computing and, in the Anos Finais, the broad statements printed beside the skills are
  groupings. A knowledge object printed inside another is its sub-topic.
- In Ensino Médio each skill is printed beside its specific competence, with no number. The
  competence is the one that the skill of the same code develops in the BNCC Computação; every
  skill beside one competence must agree, or the consolidation stops. The two texts are compared.
- Descriptors, explanations and examples are the guidance the document gives for a skill.
- The codes in "Sugestão para componente transversal" point to skills of the first volume of the
  Currículo Paulista. A code with no skill there is listed in `review` and not linked.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from consolidate import Names, same, slug  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-digital-2025"
TABLES = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"
NATIONAL = ROOT / "data" / "br" / "bncc-computacao-2022.json"
FIRST_VOLUME = ROOT / "data" / "br-sp" / "curriculo-paulista-2019.json"
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}.json"
BLOCKS = {"15": [1, 2, 3, 4, 5], "69": [6, 7, 8, 9]}


def main():
    tables = json.loads(TABLES.read_text(encoding="utf-8"))
    national = json.loads(NATIONAL.read_text(encoding="utf-8"))
    first_volume = {o["code"]: o["key"] for o in json.loads(FIRST_VOLUME.read_text(encoding="utf-8"))["objectives"]}
    national_groupings = {(g["stage"], g["type"], same(g["name"])): g["key"] for g in national["groupings"]}
    names_of = {k["key"]: k["text"] for k in national["knowledge_objects"]}
    national_topics = {(k["stage"], same(names_of[k["parent"]]) if k.get("parent") else None, same(k["text"])): k["key"]
                       for k in national["knowledge_objects"]}
    national_competences = {c["key"]: c for c in national["specific_competences"]}
    developed_nationally = {o["code"]: o["specific_competences"] for o in national["objectives"]}

    names = defaultdict(Names)
    for item in tables["items"]:
        for kind, label in (("eixo", item["axis"]), ("enunciado_geral", item["general_statement"])):
            if label:
                names[(item["stage"], kind)].add(label)

    groupings, topics, competences, objectives = {}, {}, {}, []
    unknown, no_national = [], []

    def grouping(stage, kind, label):
        identity = same(label)
        book = names[(stage, kind)]
        key = f"{FRAMEWORK}/org/{stage.lower()}-co/{kind.replace('_', '-')}/{slug(book.name(identity))}"
        groupings.setdefault(key, {"key": key, "type": kind, "stage": stage, "subject": "CO", "name": book.name(identity),
                                   "other_forms": book.other_forms(identity), "parent": None, "note": None, "pdf_page": None,
                                   "bncc": national_groupings.get((stage, kind, identity))})
        return key

    def topic(stage, label, parent, in_groupings):
        identity = (stage, parent and topics[parent]["identity"][2], same(label))
        key = f"{FRAMEWORK}/oc/{stage.lower()}-co/" + (parent.rsplit("/", 1)[-1] + "/" if parent else "") + slug(label)
        t = topics.setdefault(key, {"key": key, "identity": identity, "stage": stage, "subject": "CO", "forms": Counter(),
                                    "parent": parent, "groupings": [], "bncc": national_topics.get(identity)})
        if t["identity"] != identity:
            sys.exit(f"two knowledge objects with the key {key}")
        t["forms"][label] += 1
        t["groupings"] += [g for g in in_groupings if g not in t["groupings"]]
        return key

    for item in tables["items"]:
        stage, digits = item["stage"], item["digits"]
        in_groupings = [grouping(stage, kind, label) for kind, label in
                        (("eixo", item["axis"]), ("enunciado_geral", item["general_statement"])) if label]
        addressed, parent = [], None
        labels = [l for l in item["knowledge_objects"] if l]
        for n, label in enumerate(labels):
            parent = topic(stage, label, parent if n else None, in_groupings[:1])
        if labels:
            addressed.append(parent)
        developed = []
        if item["competence"]:
            targets = developed_nationally.get(item["code"], [])
            if len(targets) != 1:
                sys.exit(f"{item['code']}: {len(targets)} competences in the BNCC Computação, expected one")
            found = national_competences[targets[0]]
            key = f"{FRAMEWORK}/ce/{stage.lower()}-co/{found['number']}"
            known = competences.setdefault(key, {
                "key": key, "stage": stage, "area": "CO", "number": found["number"], "text": item["competence"],
                "pdf_page": item["pdf_page"],
                "bncc": found["key"],
                "text_compared": "identical" if same(item["competence"]) == same(found["text"]) else "reworded"})
            if same(known["text"]) != same(item["competence"]):
                sys.exit(f"{item['code']}: printed beside a competence other than the one of its number")
            developed.append(key)
        related = []
        for code in item["transversal"]:
            if code in first_volume:
                related.append(first_volume[code])
            else:
                unknown.append({"skill": item["code"], "code": code, "page": item["pdf_page"]})
        guidance = {k: item[k] for k in ("descriptors", "explanation", "examples") if item[k]}
        objectives.append({
            "key": item["key"], "code": item["code"], "printed_code": None, "base_code": item["code"],
            "unfolding_letter": None, "type": item["type"], "text": item["text"], "stage": stage,
            "years": BLOCKS.get(digits, [int(digits)]) if stage == "EF" else ([1, 2, 3] if stage == "EM" else []),
            "age_group": digits if stage == "EI" else None, "area": None, "subject": "CO", "sequence": item["sequence"],
            "pdf_page": item["pdf_page"], "groupings": in_groupings, "knowledge_objects": addressed,
            "specific_competences": developed, "guidance": guidance, "related": related,
        })

    knowledge_objects = []
    for t in topics.values():
        text = max(t["forms"], key=lambda f: (t["forms"][f], f))
        knowledge_objects.append({"key": t["key"], "stage": t["stage"], "subject": "CO", "text": text,
                                  "other_forms": sorted(set(t["forms"]) - {text}), "parent": t["parent"],
                                  "groupings": t["groupings"], "bncc": t["bncc"]})
        if not t["bncc"]:
            no_national.append(text)
    output = {
        "framework": FRAMEWORK,
        "title": tables["title"],
        "source": tables["source"],
        "complements": "curriculo-paulista-2019",
        "derived_from": "bncc-computacao-2022",
        "counts": {"objectives": len(objectives), "specific_competences": len(competences), "groupings": len(groupings),
                   "knowledge_objects": len(knowledge_objects),
                   "groupings_with_the_name_of_a_national_one": sum(1 for g in groupings.values() if g["bncc"]),
                   "knowledge_objects_with_the_name_of_a_national_one": sum(1 for k in knowledge_objects if k["bncc"]),
                   "skills_with_guidance": sum(1 for o in objectives if o["guidance"]),
                   "links_to_skills_of_the_first_volume": sum(len(o["related"]) for o in objectives)},
        "review": {"transversal_codes_with_no_skill_in_the_first_volume": unknown,
                   "knowledge_objects_with_no_national_counterpart": sorted(no_national)},
        "specific_competences": sorted(competences.values(), key=lambda c: c["number"]),
        "groupings": sorted(groupings.values(), key=lambda g: g["key"]),
        "knowledge_objects": sorted(knowledge_objects, key=lambda k: k["key"]),
        "objectives": objectives,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"transversal codes with no skill in the first volume: {len(unknown)} | knowledge objects with no national "
          f"counterpart: {len(no_national)}")


if __name__ == "__main__":
    main()
