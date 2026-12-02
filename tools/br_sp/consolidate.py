"""Consolidates the tables of the Currículo Paulista into groupings, knowledge objects and objectives.

Run from the repository root:  python -P tools/br_sp/consolidate.py

Reads   data/br-sp/curriculo-paulista-2019-tables.json, data/br/bncc-2018.json
Writes  data/br-sp/curriculo-paulista-2019.json

Rules. Nothing is typed by hand; every label comes from a cell of the document.

- Two cells name the same grouping, or the same knowledge object, when their texts are equal after
  removing case, accents, spacing and punctuation. The most frequent printed form is the name; the
  other forms are kept as `other_forms`.
- A label the document misprints, or prints in the singular in some tables and in the plural in
  others, is read as the form declared in PRINTED_LABEL. The printed form is kept in `other_forms`.
- A cell can name two groupings, one under the other. It is divided only when both parts are names
  the document also prints alone; otherwise it is kept whole and listed in `review`.
- A note the document appends to a label after "*-" is kept as the `note` of the grouping.
- A grouping or knowledge object is linked to the one of the BNCC that has the same name, in the
  same subject and of the same type. Equality of names is the only rule; nothing is guessed.
"""
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-2019"
TABLES = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"
BNCC = ROOT / "data" / "br" / "bncc-2018.json"
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}.json"

# Column of the table -> type of grouping (the types of the Brazil layer).
TYPES = {"field_of_activity": "campo_de_atuacao", "language_practice": "pratica_de_linguagem",
         "axis": "eixo", "grouping": "unidade_tematica"}
SLUGS = {"campo_de_atuacao": "campo-de-atuacao", "pratica_de_linguagem": "pratica-de-linguagem", "eixo": "eixo",
         "unidade_tematica": "unidade-tematica", "campo_de_experiencias": "campo-de-experiencias"}
# Labels read as another form the document prints in the same column. The first is a misprint. The
# others are thematic units of Physical Education printed in the singular in some tables and in the
# plural, as in the BNCC, in others; the decision-maker read them as the same unit.
PRINTED_LABEL = {
    ("LP", "field_of_activity", "Campo artísiticoliterário"): "Campo artístico-literário",
    ("EF", "grouping", "Dança"): "Danças",
    ("EF", "grouping", "Esporte"): "Esportes",
    ("EF", "grouping", "Ginástica"): "Ginásticas",
    ("EF", "grouping", "Práticas Corporais de Aventuras"): "Práticas corporais de aventura",
}
NOTE = re.compile(r"\*\s*-\s*")


def same(text):
    """A label reduced to what makes two printed forms the same name."""
    text = unicodedata.normalize("NFKD", text.replace("\u00ad", ""))
    return re.sub(r"[^0-9a-z]+", "", "".join(c for c in text if not unicodedata.combining(c)).lower())


def slug(text, limit=60):
    """A readable key. A long text is cut and closed with a short hash of its identity, so keys stay unique and stable."""
    text = unicodedata.normalize("NFKD", text.replace("\u00ad", ""))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    whole = re.sub(r"[^0-9a-z]+", "-", text).strip("-")
    if len(whole) <= limit:
        return whole
    return whole[:limit].rstrip("-") + "-" + hashlib.sha256(same(text).encode()).hexdigest()[:8]


class Names:
    """The names found in one column of one subject, with their printed forms."""

    def __init__(self):
        self.forms = defaultdict(Counter)

    def add(self, label):
        self.forms[same(label)][label] += 1

    def name(self, identity):
        forms = self.forms[identity]
        return max(forms, key=lambda f: (forms[f], f))

    def other_forms(self, identity):
        return sorted(set(self.forms[identity]) - {self.name(identity)})


def split_label(label, alone):
    """The names a cell holds: itself, or two names the document also prints alone."""
    if same(label) in alone:
        return [label]
    words = label.split()
    for n in range(1, len(words)):
        first, second = " ".join(words[:n]), " ".join(words[n:])
        if first.endswith("/") or second.startswith("/"):      # "Leitura /escrita" is one name
            continue
        if same(first) in alone and same(second) in alone:
            return [first, second]
    return [label]


def main():
    tables = json.loads(TABLES.read_text(encoding="utf-8"))
    bncc = json.loads(BNCC.read_text(encoding="utf-8"))
    national_groupings = {(g["stage"], g["subject"], g["type"], same(g["name"])): g["key"] for g in bncc["groupings"]}
    national_topics = {(k["stage"], k["subject"], same(k["text"])): k["key"] for k in bncc["knowledge_objects"]}

    def rows_of(item):
        return item["rows"] or [item["row"]]

    # First pass: the labels of every column, read as printed, with notes set apart.
    notes, printed, declared = {}, defaultdict(Counter), defaultdict(set)
    def clean(subject, column, label):
        if (subject, column, label) in PRINTED_LABEL:
            declared[(subject, column)].add(label)
            label = PRINTED_LABEL[(subject, column, label)]
        parts = NOTE.split(label, maxsplit=1)
        if len(parts) == 2:
            notes[(subject, column, same(parts[0]))] = parts[1].strip()
            label = parts[0].strip()
        return label

    for item in tables["items"]:
        for row in rows_of(item):
            for column in TYPES:
                if row.get(column):
                    printed[(item["subject"], column)][clean(item["subject"], column, row[column])] += 1

    # Names printed alone, used to divide a cell that holds two names.
    undivided = []
    names = defaultdict(Names)
    parts_of = {}
    for (subject, column), labels in printed.items():
        candidates = {same(l) for l in labels}
        # A name counts as printed alone only if it is not itself the junction of two other names.
        alone = {c for c in candidates if not any(c == a + b for a in candidates for b in candidates)}
        for label, n in labels.items():
            parts = split_label(label, alone)
            parts_of[(subject, column, label)] = parts
            for part in parts:
                for _ in range(n):
                    names[(subject, column)].add(part)
            if len(parts) == 1 and same(label) not in alone:
                undivided.append({"subject": subject, "column": column, "label": label})

    for (subject, column), forms in declared.items():      # the printed forms stay as other forms of the name
        for form in forms:
            names[(subject, column)].forms[same(PRINTED_LABEL[(subject, column, form)])][form] += 0

    groupings, topics, objectives = {}, {}, []

    def grouping(stage, subject, kind, identity, name, other_forms=(), parent=None, note=None, page=None):
        key = f"{FRAMEWORK}/org/{stage.lower()}-{subject.lower()}/{SLUGS[kind]}/{slug(name)}"
        if key in groupings:
            if groupings[key]["identity"] != identity:
                sys.exit(f"two groupings with the key {key}")
            if parent and groupings[key]["parent"] not in (None, parent):
                sys.exit(f"{key}: printed under two parents")
            groupings[key]["parent"] = groupings[key]["parent"] or parent
            return key
        groupings[key] = {"key": key, "identity": identity, "type": kind, "stage": stage, "subject": subject,
                          "name": name, "other_forms": list(other_forms), "parent": parent, "note": note,
                          "pdf_page": page, "bncc": national_groupings.get((stage, subject, kind, identity))}
        return key

    for field, found in tables["fields_of_experience"].items():
        grouping("EI", field, "campo_de_experiencias", same(found["name"]), found["name"], page=found["pdf_page"])

    for item in tables["items"]:
        subject, stage = item["subject"], item["stage"]
        in_groupings, addressed = [], []
        if stage == "EI":
            in_groupings.append(f"{FRAMEWORK}/org/ei-{subject.lower()}/campo-de-experiencias/{slug(tables['fields_of_experience'][subject]['name'])}")
        for row in rows_of(item) if stage == "EF" else []:
            row_groupings = {}
            for column, kind in TYPES.items():
                if not row.get(column):
                    continue
                book = names[(subject, column)]
                for part in parts_of[(subject, column, clean(subject, column, row[column]))]:
                    identity = same(part)
                    key = grouping(stage, subject, kind, identity, book.name(identity), book.other_forms(identity),
                                   note=notes.get((subject, column, identity)))
                    row_groupings.setdefault(column, []).append(key)
            if "axis" in row_groupings:      # English: the thematic unit is printed under its axis
                for key in row_groupings.get("grouping", []):
                    grouping(stage, subject, groupings[key]["type"], groupings[key]["identity"], groupings[key]["name"],
                             parent=row_groupings["axis"][0])
            row_keys = [k for keys in row_groupings.values() for k in keys]
            in_groupings += [k for k in row_keys if k not in in_groupings]
            label = row.get("knowledge_object")
            if label:
                identity = same(label)
                topic = topics.setdefault((subject, identity), {
                    "key": None, "stage": stage, "subject": subject, "forms": Counter(), "groupings": [],
                    "bncc": national_topics.get((stage, subject, identity))})
                topic["forms"][label] += 1
                topic["groupings"] += [k for k in row_keys if k not in topic["groupings"]]
                if (subject, identity) not in addressed:
                    addressed.append((subject, identity))
        objective = {k: v for k, v in item.items() if k not in ("row", "rows")}
        objective["groupings"] = in_groupings
        objective["knowledge_objects"] = addressed
        objectives.append(objective)

    for topic in topics.values():      # the key comes from the name, chosen once every form is known
        forms = topic["forms"]
        topic["text"] = max(forms, key=lambda f: (forms[f], f))
        topic["key"] = f"{FRAMEWORK}/oc/{topic['stage'].lower()}-{topic['subject'].lower()}/{slug(topic['text'])}"
    for objective in objectives:
        objective["knowledge_objects"] = [topics[t]["key"] for t in objective["knowledge_objects"]]

    knowledge_objects = []
    for topic in topics.values():
        forms, text = topic.pop("forms"), topic["text"]
        knowledge_objects.append({"key": topic["key"], "stage": topic["stage"], "subject": topic["subject"], "text": text,
                                  "other_forms": sorted(set(forms) - {text}), "groupings": topic["groupings"],
                                  "bncc": topic["bncc"]})
    if len({k["key"] for k in knowledge_objects}) != len(knowledge_objects):
        dup = [k for k, n in Counter(k["key"] for k in knowledge_objects).items() if n > 1]
        sys.exit(f"two knowledge objects with the same key: {dup[:5]}")
    for g in groupings.values():
        del g["identity"]

    without = [o["code"] for o in objectives if not o["groupings"]]
    output = {
        "framework": FRAMEWORK,
        "title": tables["title"],
        "source": tables["source"],
        "counts": {"objectives": len(objectives), "groupings": len(groupings), "knowledge_objects": len(knowledge_objects),
                   "groupings_with_the_name_of_a_bncc_grouping": sum(1 for g in groupings.values() if g["bncc"]),
                   "knowledge_objects_with_the_name_of_a_bncc_one": sum(1 for k in knowledge_objects if k["bncc"])},
        "review": {
            "labels_read_as_another_printed_form": [{"subject": s, "column": c, "printed": p, "read_as": r}
                                                    for (s, c, p), r in PRINTED_LABEL.items()],
            "cells_naming_two_groupings": [{"subject": s, "column": c, "printed": l, "read_as": p}
                                           for (s, c, l), p in sorted(parts_of.items()) if len(p) > 1],
            "cells_that_may_name_two_groupings_kept_whole": undivided,
            "objectives_without_grouping": without,
            "ensino_fundamental_objectives_without_knowledge_object": [o["code"] for o in objectives
                                                                       if o["stage"] == "EF" and not o["knowledge_objects"]],
        },
        "groupings": sorted(groupings.values(), key=lambda g: g["key"]),
        "knowledge_objects": sorted(knowledge_objects, key=lambda k: k["key"]),
        "objectives": objectives,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    r = output["review"]
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"cells divided: {len(r['cells_naming_two_groupings'])} | kept whole: {len(undivided)} | without grouping: "
          f"{len(without)} | EF without knowledge object: {len(r['ensino_fundamental_objectives_without_knowledge_object'])}")


if __name__ == "__main__":
    main()
