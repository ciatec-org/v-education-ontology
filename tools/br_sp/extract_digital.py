"""Extracts the curriculum organisers of "Educação Digital e Midiática: complemento ao Currículo Paulista".

Run from the repository root:  python -P tools/br_sp/extract_digital.py

Input   sources/br-sp/educayiyeo-digital-e-midiyatica-corrigido-27-01-26.pdf
        (official source; its hash is checked before extracting)
Output  data/br-sp/curriculo-paulista-digital-2025-tables.json: one record per skill, with the
        other cells of its table row.

Rules. Those of extract_tables.py, whose reading of cells is reused. Particular to this document:

- The organisers have a different set of columns in each stage. The role of a cell is the header
  above it: a cell belongs to the header whose width contains it (HEADERS).
- A code is printed as "(EF01CO01)", at the start of its cell. One cell holds one skill. One code
  is printed with a digit too many (PRINTED_CODE); any other irregular form stops the extraction.
- Under the header of the skills, the Anos Finais tables print a second cell with no code: the
  broad statement that the skills of the row detail. Under the header of the knowledge objects
  they print two cells: an object and, inside it, a more specific one.
- The column "Sugestão para componente transversal" lists codes of other skills of the Currículo
  Paulista. They are kept as codes.
- The number of the page, printed at its foot, can fall inside the last cell; a line that is only
  that number is no text of the cell.
- A row can break across pages. The first row of a page whose skills cell does not open with a
  code continues the last row of the page before; each cell is appended to the cell above.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_tables import EDGE, FULL_STOPS, cell_texts, grid, join_lines, lexicon, normalise  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-digital-2025"
SOURCE = ROOT / "sources" / "br-sp" / "educayiyeo-digital-e-midiyatica-corrigido-27-01-26.pdf"
SHA256 = "a59a5e3f64ce19a016eb93b24c90899c4af9eafcbeeae8a15ab125c3ef1eeb93"  # sources/br-sp/README.md
URL = ("https://efape.educacao.sp.gov.br/curriculopaulista/wp-content/uploads/2026/01/"
       "educayiyeo-digital-e-midiyatica-corrigido-27-01-26.pdf")
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"

# The "(" is optional: one code is printed without it (EF07CO08, PDF page 52).
CODE = re.compile(r"\(?\s*(?<![A-Za-z0-9])(E[IFM])(\d{2})CO(\d{2})\s*\)")
ANY_CO = re.compile(r"E[IFM]\s?\d{2}\s?CO\s?\d{1,3}")
# A code printed in an irregular form, read as the regular code: PDF page 41, after EF05CO10, the last
# skill of year 5, whose text is that of EF05CO11 in the BNCC Computação.
PRINTED_CODE = {"EF05CO011": "EF05CO11"}
OTHER_CODE = re.compile(r"E[IFM]\d{2}[A-Z]{2,3}\d{2,3}[A-Z]?\*?")
# Header of a column, as printed (line breaks removed) -> role of the cells under it.
HEADERS = {"Eixos da Computação": "axis", "Objeto de Conhecimento": "knowledge_object", "Ano": "year",
           "Habilidades": "skills", "Habilidade": "skills", "Descritores de aprendizagem": "descriptors",
           "Sugestão para componente transversal": "transversal", "Exemplos": "examples",
           "Explicação da Habilidade": "explanation", "Competência Específica": "competence"}


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    pages = [normalise(p.get_text()) for p in doc]
    for printed, code in PRINTED_CODE.items():
        pages = [text.replace(printed, code) for text in pages]
    in_text_layer = Counter()
    for pno, text in enumerate(pages, start=1):
        for printed in ANY_CO.findall(text):
            if not re.fullmatch(r"E[IFM]\d{2}CO\d{2}", printed):
                sys.exit(f"page {pno}: code printed in an unknown form: {printed}")
            in_text_layer[printed] += 1
    plain, hyphenated = lexicon(pages)

    rows, columns, odd = [], None, []
    for pno, page in enumerate(doc, start=1):
        cells = grid(page)
        texts = cell_texts(page, cells)
        for printed, code in PRINTED_CODE.items():
            texts = {i: t.replace(printed, code) for i, t in texts.items()}
        texts = {i: "\n".join(l for l in t.split("\n") if l.strip() != str(pno)) for i, t in texts.items()}
        if not any(CODE.search(t) for t in texts.values()):
            continue
        header = {i: HEADERS[flat(texts[i])] for i in texts if flat(texts[i]) in HEADERS}
        if header:
            columns = sorted((cells[i][0], cells[i][2], role) for i, role in header.items())
        if not columns:
            sys.exit(f"page {pno}: codes before any table header")

        def role_of(i):
            centre = (cells[i][0] + cells[i][2]) / 2
            found = [role for x0, x1, role in columns if x0 - EDGE <= centre <= x1 + EDGE]
            return found[0] if len(found) == 1 else None

        body = [i for i in texts if i not in header and role_of(i)]
        under = [i for i in body if role_of(i) == "skills"]
        # with two cells under the header, the one on the right holds the skill
        right = max((cells[i][0] for i in under), default=0)
        skills = sorted((i for i in under if abs(cells[i][0] - right) < EDGE), key=lambda i: cells[i][1])
        first_of_page = True
        for i in skills:
            top, bottom = cells[i][1], cells[i][3]
            raw = texts[i]
            opens = CODE.match(raw.strip())
            if not opens and not (first_of_page and rows and pno == rows[-1]["pages"][-1] + 1):
                sys.exit(f"page {pno}: a cell of skills with no code, and not the top of the next page: {raw[:50]!r}")
            beside = {}
            for j in body:
                if j != i and min(cells[j][3], bottom) - max(cells[j][1], top) > 0.5 * (bottom - top):
                    beside.setdefault(role_of(j), []).append((cells[j][0], texts[j]))
            beside = {role: [t for _, t in sorted(found)] for role, found in beside.items()}
            if opens:
                rows.append({"page": pno, "pages": [pno], "skill": raw, "beside": beside})
            else:
                last = rows[-1]
                last["pages"].append(pno)
                last["skill"] += "\n" + raw
                for role, found in beside.items():
                    if role in ("axis", "knowledge_object", "competence", "skills", "year"):
                        continue        # merged cells of the row, already read where they start
                    known = last["beside"].setdefault(role, [""])
                    known[-1] = (known[-1] + "\n" + found[-1]).strip()
            first_of_page = False

    decisions, other_hyphens, items = [], [], []
    for row in rows:
        m = CODE.match(row["skill"].strip())
        stage, digits, sequence = m.groups()
        code = f"{stage}{digits}CO{sequence}"
        text = join_lines(row["skill"].strip()[m.end():], plain, hyphenated, decisions, f"{code} p{row['page']}")
        b = row["beside"]

        def cell(role, n=-1):
            found = b.get(role) or []
            return join_lines(found[n], plain, hyphenated, other_hyphens, f"{role} p{row['page']}") if found else None

        objects = [join_lines(t, plain, hyphenated, other_hyphens, f"object p{row['page']}") for t in b.get("knowledge_object", [])]
        if len(b.get("skills", [])) > 1 or len(objects) > 2 or len(b.get("axis", [])) > 1:
            odd.append({"code": code, "page": row["page"], "cells": {r: len(v) for r, v in b.items()}})
        items.append({
            "key": f"{FRAMEWORK}/{code}", "code": code, "type": "habilidade" if stage != "EI" else "objetivo_de_aprendizagem",
            "text": text, "stage": stage, "digits": digits, "sequence": int(sequence), "pdf_page": row["page"],
            "pages": row["pages"], "axis": cell("axis"), "competence": cell("competence"),
            "general_statement": cell("skills"), "knowledge_objects": objects, "year": cell("year"),
            "descriptors": cell("descriptors"), "explanation": cell("explanation"), "examples": cell("examples"),
            "transversal": OTHER_CODE.findall(b["transversal"][-1]) if b.get("transversal") else [],
            "transversal_printed": cell("transversal"),
        })

    codes = Counter(i["code"] for i in items)
    output = {
        "framework": FRAMEWORK,
        "title": "Educação Digital e Midiática: complemento ao Currículo Paulista",
        "source": {"file": f"sources/br-sp/{SOURCE.name}", "sha256": real, "url": URL},
        "extractor": "extract_digital.py 0.1",
        "counts": {"objectives": len(items), "by_stage": dict(Counter(i["stage"] for i in items))},
        "review": {
            "codes_in_text_layer_not_extracted": sorted(set(in_text_layer) - set(codes)),
            "codes_extracted_more_than_once": sorted(c for c, n in codes.items() if n > 1),
            "rows_continued_on_another_page": [{"code": i["code"], "pages": i["pages"]} for i in items if len(i["pages"]) > 1],
            "rows_with_unexpected_cells": odd,
            "codes_printed_in_irregular_form": PRINTED_CODE,
            "texts_not_ending_in_a_full_stop": [i["code"] for i in items if not i["text"].endswith(FULL_STOPS)],
            "skills_without_axis_or_competence": [i["code"] for i in items if not (i["axis"] or i["competence"])],
            "ensino_fundamental_skills_without_knowledge_object": [i["code"] for i in items if i["stage"] == "EF" and not i["knowledge_objects"]],
        },
        "hyphenation": decisions,
        "hyphenation_in_other_cells": other_hyphens,
        "items": items,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(" | ".join(f"{k}: {len(v)}" for k, v in output["review"].items()))
    print(f"hyphens without evidence: {len(decisions)} + {len(other_hyphens)}")


if __name__ == "__main__":
    main()
