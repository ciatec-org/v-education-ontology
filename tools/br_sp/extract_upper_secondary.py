"""Extracts the curriculum tables of the Currículo Paulista, Ensino Médio volume.

Run from the repository root:  python -P tools/br_sp/extract_upper_secondary.py

Input   sources/br-sp/CURRICULO-PAULISTA-etapa-Ensino-Medio_ISBN.pdf
        (official source; its hash is checked before extracting)
Output  data/br-sp/curriculo-paulista-em-2020-tables.json: one record per skill, with the competence,
        the grouping and the knowledge objects of its table row.

Rules. Those of extract_tables.py, whose reading of cells is reused. Particular to this volume:

- Every table has four columns: competence, skills, grouping, knowledge objects. The header of the
  third column names the type of grouping of the area.
- A code is printed as "(EM13LGG101)". A final letter marks a skill unfolded from a BNCC skill
  (PDF page 49). A cell can hold several unfolded skills; they share the rest of the row.
- A row can break across pages. The first row of a page, when its skills cell does not open with a
  code, continues the last row of the page before: each of its cells is appended to the cell above.
  Any other row with no code belongs to another table and is only counted.
- In the cell of knowledge objects, a line in bold names the curriculum component the following
  objects belong to. An object ends at a line that ends in a full stop.
- The competence of a row is the number that opens the cell of the first column. When that cell is
  empty or continues another, the number is the one of the row before.
- PDF page 49 explains the codes with examples; it holds no skill (EXAMPLE_PAGES).
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_tables import EDGE, FULL_STOPS, SAME_LINE, grid, join_lines, lexicon, normalise  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-em-2020"
SOURCE = ROOT / "sources" / "br-sp" / "CURRICULO-PAULISTA-etapa-Ensino-Medio_ISBN.pdf"
SHA256 = "e4c262968644a78181a308af6dea4f7d06260e4c232b61548479fe69b4d2da04"  # sources/br-sp/README.md
URL = ("https://efape.educacao.sp.gov.br/curriculopaulista/wp-content/uploads/2023/02/"
       "CURR%C3%8DCULO-PAULISTA-etapa-Ensino-M%C3%A9dio_ISBN.pdf")
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"

AREAS = ("LGG", "LP", "MAT", "CNT", "CHS")
CODE = re.compile(r"\(\s*(EM13)(LGG|LP|MAT|CNT|CHS)(\d{2,3})([A-Z]?)\s*\)")
ANY_CODE = re.compile(r"EM\s?\d{2}\s?[A-Z]{2,3}\s?\d{2,3}[A-Z]?")
STRICT_CODE = re.compile(r"EM13(LGG|LP|MAT|CNT|CHS)\d{2,3}[A-Z]?")
EXAMPLE_PAGES = {49: "explanation of the codes"}
HEADERS = ("COMPETÊNCIAS", "HABILIDADES", "OBJETOS DE CONHECIMENTO")


def cell_lines(page, cells):
    """The lines of each cell, top to bottom, as (text, bold): bold when every word of the line is."""
    spans = [(s["bbox"], "Bold" in s["font"]) for b in page.get_text("dict")["blocks"] for l in b.get("lines", [])
             for s in l["spans"] if s["text"].strip()]

    def bold(x, y):
        for (x0, y0, x1, y1), is_bold in spans:
            if x0 - 0.5 <= x <= x1 + 0.5 and y0 <= y <= y1:
                return is_bold
        return False

    words = {}
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        cx, cy = x0 + 1, (y0 + y1) / 2
        for i, (a, top, b, bottom) in enumerate(cells):
            if a - EDGE <= cx < b and top <= cy < bottom:
                words.setdefault(i, []).append((y0, x0, normalise(word), bold(cx, cy)))
                break
    lines = {}
    for i, found in words.items():
        found.sort()
        rows, last_y = [], None
        for y, x, w, is_bold in found:
            if last_y is None or y - last_y > SAME_LINE:
                rows.append([])
                last_y = y
            rows[-1].append((x, w, is_bold))
        lines[i] = [(" ".join(w for _, w, _ in sorted(r)), all(b for _, _, b in r)) for r in rows]
    return lines


def text_of(lines):
    return "\n".join(t for t, _ in lines)


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    pages = [normalise(p.get_text()) for p in doc]
    for pno, text in enumerate(pages, start=1):
        for printed in ANY_CODE.findall(text):
            if not STRICT_CODE.fullmatch(printed):
                sys.exit(f"page {pno}: code printed in an unknown form: {printed}")
    plain, hyphenated = lexicon(pages)

    rows, incomplete, other_rows = [], [], Counter()
    header = None
    for pno, page in enumerate(doc, start=1):
        if pno in EXAMPLE_PAGES:
            continue
        cells = grid(page)
        if not cells:
            continue
        lines = cell_lines(page, cells)
        columns = sorted({round(c[0]) for c in cells})
        if len(columns) != 4:
            if any(CODE.search(text_of(l)) for l in lines.values()):
                sys.exit(f"page {pno}: codes in a table of {len(columns)} columns")
            continue

        first_of_page = True

        def column(i):
            return min(range(4), key=lambda n: abs(columns[n] - cells[i][0]))

        def beside(i, n):
            """The lines of the cell of column n in the row of cell i."""
            top, bottom = cells[i][1], cells[i][3]
            found = [j for j in range(len(cells)) if column(j) == n
                     and min(cells[j][3], bottom) - max(cells[j][1], top) > 0.5 * (bottom - top)]
            if len(found) > 1:
                sys.exit(f"page {pno}: two cells of column {n} beside the row at y={top:.0f}")
            return lines.get(found[0], []) if found else []

        for i in sorted((i for i in range(len(cells)) if column(i) == 1), key=lambda i: cells[i][1]):
            skills, competence, grouping, objects = lines.get(i, []), beside(i, 0), beside(i, 2), beside(i, 3)
            if text_of(skills).strip() == "HABILIDADES":
                header = " ".join(t for t, _ in grouping)
                first_of_page = False
                continue
            if not (skills or grouping or objects):
                continue
            if CODE.match(text_of(skills).strip()):
                rows.append({"page": pno, "pages": [pno], "grouping_header": header, "competence": competence,
                             "skills": skills, "grouping": grouping, "objects": objects})
            elif rows and first_of_page and pno == rows[-1]["pages"][-1] + 1:
                last = rows[-1]
                last["pages"].append(pno)
                last["skills"] += skills
                last["grouping"] += grouping
                last["objects"] += objects
                if competence and not re.match(r"\d+\s*\.", competence[0][0]):
                    last["competence"] += competence
            else:
                other_rows[pno] += 1      # a row of another table: no code, and not the top of the next page
            first_of_page = False

    decisions, other_hyphens = [], []
    items, competence_texts, competence_pages, objects_without_stop = [], {}, {}, []
    number = None
    for row in rows:
        raw = text_of(row["skills"])
        matches = list(CODE.finditer(raw))
        if raw[:matches[0].start()].strip():
            sys.exit(f"page {row['page']}: text before the first code of a cell: {raw[:60]!r}")
        area = matches[0].group(2)
        competence = join_lines(text_of(row["competence"]), plain, hyphenated, other_hyphens, f"competence p{row['page']}")
        opened = re.match(r"(\d+)\s*\.\s*", competence)
        if opened:
            number = int(opened.group(1))
            competence_texts.setdefault((("LGG" if area == "LP" else area), number), Counter())[competence[opened.end():]] += 1
            competence_pages.setdefault((("LGG" if area == "LP" else area), number), row["page"])
        elif number is None:
            sys.exit(f"page {row['page']}: no competence before the first row")
        grouping = join_lines(text_of(row["grouping"]), plain, hyphenated, other_hyphens, f"grouping p{row['page']}")

        # knowledge objects: a bold line opens a component; an object ends at a full stop
        objects, component, piece = [], None, []
        def close(context):
            if piece:
                text = join_lines("\n".join(piece), plain, hyphenated, other_hyphens, context)
                objects.append({"component": component, "text": text})
                if not text.endswith(FULL_STOPS):
                    objects_without_stop.append({"page": row["page"], "text": text})
                piece.clear()
        for text, bold in row["objects"]:
            if bold:
                close(f"object p{row['page']}")
                component = text.strip()
                continue
            piece.append(text)
            if text.rstrip().endswith(FULL_STOPS):
                close(f"object p{row['page']}")
        close(f"object p{row['page']}")

        for m, nxt in zip(matches, matches[1:] + [None]):
            _, code_area, sequence, letter = m.groups()
            code = f"EM13{code_area}{sequence}{letter}"
            text = join_lines(raw[m.end():nxt.start() if nxt else len(raw)], plain, hyphenated, decisions, f"{code} p{row['page']}")
            if not text:
                sys.exit(f"{code} on page {row['page']}: empty text")
            if not text.endswith(FULL_STOPS):
                incomplete.append(code)
            items.append({
                "key": f"{FRAMEWORK}/{code}", "code": code, "base_code": f"EM13{code_area}{sequence}",
                "unfolding_letter": letter or None, "type": "habilidade", "text": text, "stage": "EM",
                "years": [1, 2, 3], "area": "LGG" if code_area == "LP" else code_area,
                "subject": "LP" if code_area == "LP" else None, "sequence": int(sequence),
                "pdf_page": row["page"], "pages": row["pages"], "competence_number": number,
                "grouping_header": row["grouping_header"], "grouping": grouping, "knowledge_objects": objects,
            })

    codes = Counter(i["code"] for i in items)
    in_text_layer = Counter()
    for pno, text in enumerate(pages, start=1):
        if pno not in EXAMPLE_PAGES:
            for m in CODE.finditer(text):
                in_text_layer["".join(m.groups())] += 1
    competences = []
    for (area, n), forms in sorted(competence_texts.items()):
        whole = [f for f in forms if f.endswith(FULL_STOPS)]
        if not whole:
            sys.exit(f"competence {n} of {area}: no cell prints it whole")
        text = max(whole, key=lambda f: (forms[f], len(f)))
        competences.append({"key": f"{FRAMEWORK}/ce/em-{area.lower()}/{n}", "area": area, "number": n, "text": text,
                            "pdf_page": competence_pages[(area, n)],
                            "forms_printed": len(forms)})
    output = {
        "framework": FRAMEWORK,
        "title": "Currículo Paulista: etapa Ensino Médio",
        "source": {"file": f"sources/br-sp/{SOURCE.name}", "sha256": real, "url": URL},
        "extractor": "extract_upper_secondary.py 0.1",
        "counts": {"objectives": len(items), "unfolded": sum(1 for i in items if i["unfolding_letter"]),
                   "by_area": dict(Counter(re.sub(r"\d+[A-Z]?$", "", i["code"][4:]) for i in items))},
        "review": {
            "codes_in_text_layer_not_extracted": sorted(set(in_text_layer) - set(codes)),
            "codes_extracted_more_than_once": sorted(c for c, n in codes.items() if n > 1),
            "occurrence_count_mismatch": sorted(c for c in codes if codes[c] != in_text_layer[c]),
            "example_pages": {str(p): why for p, why in EXAMPLE_PAGES.items()},
            "pages_with_rows_of_other_tables": {str(p): n for p, n in sorted(other_rows.items())},
            "rows_continued_on_another_page": [{"code": i["code"], "pages": i["pages"]} for i in items if len(i["pages"]) > 1],
            "texts_not_ending_in_a_full_stop": incomplete,
            "knowledge_objects_not_ending_in_a_full_stop": objects_without_stop,
            "skills_whose_code_names_another_competence": [i["code"] for i in items if i["subject"] is None
                                                           and i["code"][-3 if not i["unfolding_letter"] else -4] != str(i["competence_number"])],
            "skills_without_grouping": [i["code"] for i in items if not i["grouping"]],
            "skills_without_knowledge_objects": [i["code"] for i in items if not i["knowledge_objects"]],
        },
        "hyphenation": decisions,
        "hyphenation_in_other_cells": other_hyphens,
        "competences": competences,
        "items": items,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    r = output["review"]
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(" | ".join(f"{k}: {len(v)}" for k, v in r.items()))
    print(f"competences: {len(competences)} | hyphens without evidence: {len(decisions)} + {len(other_hyphens)}")


if __name__ == "__main__":
    main()
