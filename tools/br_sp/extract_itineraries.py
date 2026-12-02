"""Extracts the skills of the formative itineraries printed in the Currículo Paulista, Ensino Médio.

Run from the repository root:  python -P tools/br_sp/extract_itineraries.py

Input   sources/br-sp/CURRICULO-PAULISTA-etapa-Ensino-Medio_ISBN.pdf
Output  data/br-sp/curriculo-paulista-em-2020-itineraries.json

Rules. Those of extract_tables.py, whose reading of cells is reused. Particular to these tables:

- The volume prints one organiser per itinerary (PDF pages 205 to 294). Each repeats the skills
  related to the general competences and those of the areas it combines, so a code is printed in
  several tables.
- A code is printed as "(EMIFCG01)"; one is printed with a space, "(EMIFMAT 06)". A skill is the
  text from its code to the next code of the cell.
- A cell at the top of a page that does not open with a code continues the last skill of the same
  column on the page before.
- A line in capitals names a structuring axis or heads a column; it is no text of a skill.
- The text of a skill is the form printed most often among its occurrences that end in a full
  stop. Every other form is kept in `review`, with the pages that print it.
"""
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_tables import FULL_STOPS, cell_texts, grid, join_lines, lexicon, normalise  # noqa: E402
from extract_upper_secondary import SHA256, SOURCE, URL  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-em-2020"
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-itineraries.json"

CODE = re.compile(r"\(\s*EMIF\s?(CG|LGG|MAT|CNT|CHS|FTP)\s?(\d{2})\s*\)")
ANY_CODE = re.compile(r"EMIF\s?[A-Z]{2,4}\s?\d{1,3}")
SCOPES = ("CG", "LGG", "MAT", "CNT", "CHS", "FTP")
EDGE = 3.0


def without_capitals(text):
    """The lines of a cell that are not written in capitals."""
    return "\n".join(l for l in text.split("\n") if not (l.isupper() and not CODE.search(l)))


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    pages = [normalise(p.get_text()) for p in doc]
    plain, hyphenated = lexicon(pages)
    in_text_layer = Counter()
    for text in pages:
        for printed in ANY_CODE.findall(text):
            m = re.fullmatch(r"EMIF\s?(CG|LGG|MAT|CNT|CHS|FTP)\s?(\d{2})", printed)
            if not m:
                sys.exit(f"code printed in an unknown form: {printed}")
        for m in CODE.finditer(text):
            in_text_layer["EMIF" + m.group(1) + m.group(2)] += 1

    occurrences, decisions, continued = defaultdict(list), [], []
    last = {}       # column -> the last skill read in it on the page before
    for pno, page in enumerate(doc, start=1):
        cells = grid(page)
        texts = cell_texts(page, cells)
        here = {}
        seen = set()
        for i in sorted(texts, key=lambda i: (cells[i][1], cells[i][0])):
            column = round(cells[i][0])
            raw = without_capitals(texts[i])
            matches = list(CODE.finditer(raw))
            lead = raw[:matches[0].start() if matches else len(raw)].strip()
            if column not in seen:
                seen.add(column)
                previous = next((o for c, o in last.items() if abs(c - column) < EDGE), None)
                if lead and previous:
                    previous["raw"] += "\n" + lead
                    previous["pages"].append(pno)
                    continued.append({"code": previous["code"], "to_page": pno})
                    if not matches:
                        here[column] = previous
            for m, nxt in zip(matches, matches[1:] + [None]):
                occurrence = {"code": "EMIF" + m.group(1) + m.group(2), "pages": [pno],
                              "raw": raw[m.end():nxt.start() if nxt else len(raw)]}
                occurrences[occurrence["code"]].append(occurrence)
                here[column] = occurrence
            if not matches and column not in here:
                here[column] = None
        last = {c: o for c, o in here.items() if o}

    items, variants, incomplete = [], [], []
    for code in sorted(occurrences, key=lambda c: (SCOPES.index(c[4:-2]), c[-2:])):
        forms = defaultdict(list)
        for o in occurrences[code]:
            forms[join_lines(o["raw"], plain, hyphenated, decisions, f"{code} p{o['pages'][0]}")].append(o["pages"][0])
        whole = [f for f in forms if f.endswith(FULL_STOPS)]
        if not whole:
            sys.exit(f"{code}: no occurrence ends in a full stop")
        text = max(whole, key=lambda f: (len(forms[f]), f))
        first = min(p for f in forms for p in forms[f])
        for form, where in forms.items():
            if form != text:
                variants.append({"code": code, "pages": where, "text": form})
        items.append({"key": f"{FRAMEWORK}/{code}", "code": code, "scope": code[4:-2], "sequence": int(code[-2:]),
                      "type": "habilidade", "text": text, "stage": "EM", "pdf_page": first,
                      "pages": sorted(p for f in forms for p in forms[f]), "occurrences_with_this_text": len(forms[text])})

    extracted = Counter({c: len(o) for c, o in occurrences.items()})
    output = {
        "framework": FRAMEWORK,
        "source": {"file": f"sources/br-sp/{SOURCE.name}", "sha256": real, "url": URL},
        "extractor": "extract_itineraries.py 0.1",
        "counts": {"skills": len(items), "by_scope": dict(Counter(i["scope"] for i in items)),
                   "occurrences": sum(extracted.values())},
        "review": {
            "codes_in_text_layer_not_extracted": sorted(set(in_text_layer) - set(extracted)),
            "occurrence_count_mismatch": sorted(c for c in extracted if extracted[c] != in_text_layer[c]),
            "skills_continued_on_another_page": len(continued),
            "other_forms_printed": variants,
        },
        "hyphenation": decisions,
        "items": items,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    r = output["review"]
    print(f"{FRAMEWORK} itineraries: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"not extracted: {r['codes_in_text_layer_not_extracted']} | count mismatch: {r['occurrence_count_mismatch']} | "
          f"continued: {len(continued)} | other forms: {len(variants)} | hyphens without evidence: {len(decisions)}")


if __name__ == "__main__":
    main()
