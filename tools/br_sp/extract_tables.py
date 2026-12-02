"""Extracts the curriculum tables of the Currículo Paulista (Educação Infantil and Ensino Fundamental).

Run from the repository root:  python -P tools/br_sp/extract_tables.py

Input   sources/br-sp/Curriculo_Paulista-etapas-Educacao-Infantil-e-Ensino-Fundamental-ISBN.pdf
        (official source; its hash is checked before extracting)
Output  data/br-sp/curriculo-paulista-2019-tables.json: one record per objective, with the other
        cells of its table row (grouping, year, knowledge object and, where printed, field of
        activity, language practice or axis).

Rules. The same as tools/br_bncc/METHOD.md: what the page prints is what the data carries; nothing
is typed by hand; the extractor fails instead of guessing. Particular to this document:

- The tables are rebuilt from the rules drawn on the page. Each cell is drawn with its own borders,
  so merged cells keep their real height. A line of text belongs to the cell that contains it.
- The cell of the objectives is the one that holds codes. The other cells of a row are those that
  overlap it vertically; their roles follow the column order of each subject (LAYOUT).
- A code is printed as "(EF03CI10B)" or "(EF02EF13*)". The letter marks an objective unfolded from
  a BNCC skill; the asterisk marks one created for this curriculum (PDF pages 29 and 30).
- A cell can hold several objectives; two codes can share one text, printed as
  "(EF02HI04 e EF02HI05) ...".
- A cell at the top of a page with text and no code continues the last objective of the previous
  page; each case is recorded in `review`.
- Some pages of running text quote codes as examples; they hold no objective (EXAMPLE_PAGES).
- A few rows are repeated in several tables. Every occurrence is kept in `pages`; the text comes
  from the last one, and `review` lists any code whose occurrences print different texts.
- A few codes are printed in an irregular form (PRINTED_CODE). Any other irregular form stops the
  extraction.
- A hyphen at the end of a line is decided by the document's own lexicon: if the word occurs
  hyphenated inside a line and never joined, the hyphen stays; if it occurs joined, the parts are
  joined. With no evidence either way, the hyphen stays in two cases: a verb followed by an
  unstressed pronoun ("sustentá-los", "valer-se") and a prefix that carries its own accent
  ("pré-definidos"). Otherwise the parts are
  joined. Each decision with no evidence is recorded in `hyphenation` for visual checking.
"""
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "curriculo-paulista-2019"
SOURCE = ROOT / "sources" / "br-sp" / "Curriculo_Paulista-etapas-Educacao-Infantil-e-Ensino-Fundamental-ISBN.pdf"
SHA256 = "f66612bba5f7a5e282a05bdcdfaad9761f34a2097b701f02b55321f1d9ffb500"  # sources/br-sp/README.md
URL = ("https://efape.educacao.sp.gov.br/curriculopaulista/wp-content/uploads/2023/02/"
       "Curriculo_Paulista-etapas-Educa%C3%A7%C3%A3o-Infantil-e-Ensino-Fundamental-ISBN.pdf")
OUTPUT = ROOT / "data" / "br-sp" / f"{FRAMEWORK}-tables.json"

# The "(" is optional: the document prints two codes without it (EF05EF05A, PDF 196; EF67LP24A, PDF 132).
CODE = re.compile(r"\(?\s*(?<![A-Za-z0-9])(E[IF])(\d{2})([A-Z]{2})(\d{2,3})([A-Z]?)\s?(\*?)\s*\)")
# Two codes printed for one text, as "(EF02HI04 e EF02HI05) ...": both objectives get the same text.
SHARED = re.compile(r"\(\s*(E[IF]\d{2}[A-Z]{2}\d{2,3}[A-Z]?\*?)\s+e\s+\(?\s*(?=E[IF]\d{2})")
# Codes the document prints in an irregular form, read as the regular code. Each was checked on the
# page: the neighbouring rows give the year and the sequence.
PRINTED_CODE = {
    "EF069AR16": ("EF06AR16", "PDF 169, between EF06AR15 and EF06AR17"),
    "EF9AR10": ("EF09AR10", "PDF 176"),
}
LOOSE_CODE = re.compile(r"\(\s*(E[IF]\s?\d{1,4}\s?[A-Z]{1,3}\s?\d{1,4}\s?[A-Z]?)\s?\*?\s*\)")
STRICT_CODE = re.compile(r"E[IF]\d{2}[A-Z]{2}\d{2,3}[A-Z]?")
# Pages of running text that quote codes as examples. They hold no objective of their own.
EXAMPLE_PAGES = {29: "explanation of the codes", 30: "explanation of the codes", 76: "example of the Portuguese organiser",
                 159: "explanation of the Art codes", 190: "explanation of the Physical Education codes"}
# Column order of the tables, by subject, as printed in the header row of each table
# (PDF pages 85, 160, 191, 209, 234, 279, 313, 344 and 383).
FOUR = ["grouping", "year", "objectives", "knowledge_object"]
LAYOUT = {"LP": ["field_of_activity", "language_practice", "year", "objectives", "knowledge_object"],
          "LI": ["grouping", "year", "axis", "objectives", "knowledge_object"],
          "AR": FOUR, "EF": FOUR, "MA": FOUR, "CI": FOUR, "GE": FOUR, "HI": FOUR, "ER": FOUR}

LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "\u00ad": ""}
YEAR_BLOCKS = {"15": [1, 2, 3, 4, 5], "69": [6, 7, 8, 9], "12": [1, 2], "35": [3, 4, 5], "67": [6, 7], "89": [8, 9]}
EI_FIELDS = {"EO", "CG", "TS", "EF", "ET"}
# Fields of experience of Educação Infantil. They head the lists of objectives instead of filling a
# column; each name must be found on a page of its list, or the extraction stops.
FIELD_NAMES = {"EO": "O eu, o outro e o nós", "CG": "Corpo, gestos e movimentos", "TS": "Traços, sons, cores e formas",
               "EF": "Escuta, fala, pensamento e imaginação", "ET": "Espaços, tempos, quantidades, relações e transformações"}
FIELD_PAGES = range(45, 54)
WORD = r"[A-Za-zÀ-ÖØ-öø-ÿ]+"
SAME_LINE = 2.5      # points: two pieces of text closer than this vertically are on the same line
RULE = 2.5           # points: a drawn rectangle thinner than this is a rule
EDGE = 3.0           # points: tolerance when matching the ends of rules and the edges of cells
MIN_CELL = 20.0      # points: a piece of vertical rule shorter than this is one text line tall, not a cell
FULL_STOPS = (".", ".”", '."', ".)")
ACCENTED_PREFIXES = {"pré", "pós", "pró", "recém", "além"}    # "pré-definidos"
ENCLITIC_AFTER_VOWEL = re.compile(r"l[oa]s?")          # "codificá-los"
ENCLITIC_AFTER_CONSONANT = re.compile(r"se|[oa]s|lhes?")  # "valer-se", "deixando-os"


def normalise(text):
    for a, b in LIGATURES.items():
        text = text.replace(a, b)
    return unicodedata.normalize("NFC", text)


def replace_printed(text):
    for printed, (code, _) in PRINTED_CODE.items():
        text = text.replace(printed, code)
    return text


def lexicon(pages):
    """Words as they occur inside a line: the evidence for end-of-line hyphens."""
    plain, hyphenated = Counter(), Counter()
    for text in pages:
        body = re.sub(r"-\s*\n", "\x00", text)  # hide end-of-line hyphens
        for w in re.findall(rf"{WORD}(?:-{WORD})+", body):
            hyphenated[w.lower()] += 1
        for w in re.findall(WORD, re.sub(rf"{WORD}(?:-{WORD})+", " ", body)):
            plain[w.lower()] += 1
    return plain, hyphenated


def join_lines(text, plain, hyphenated, decisions, context):
    """Joins the lines of a cell, deciding each end-of-line hyphen."""
    def decide(m):
        left, right = m.group(1), m.group(2)
        joined, kept = (left + right).lower(), f"{left}-{right}".lower()
        if hyphenated[kept] and not plain[joined]:
            return f"{left}-{right}"
        if plain[joined]:
            return left + right
        if not hyphenated[kept]:
            reason = None
            if ENCLITIC_AFTER_VOWEL.fullmatch(right) and left[-1] in "áêíô":
                reason = "kept: verb and pronoun"
            elif ENCLITIC_AFTER_CONSONANT.fullmatch(right) and re.search(r"(r|rem|ndo)$", left):
                reason = "kept: verb and pronoun"
            elif left.lower() in ACCENTED_PREFIXES:
                reason = "kept: prefix with its own accent"
            decisions.append({"context": context, "hyphenated": f"{left}-{right}", "joined": left + right,
                              "decision": reason or "joined"})
            if reason:
                return f"{left}-{right}"
        return left + right

    text = re.sub(rf"({WORD})-\s*\n\s*({WORD})", decide, text)
    text = re.sub(r"/\s*\n\s*", "/", text)
    return re.sub(r"\s+", " ", text).strip()


def grid(page):
    """The cells of the tables of a page, as (x0, y0, x1, y1), from the rules drawn on it.

    The document does not draw its tables uniformly, so two kinds of evidence are combined. A column
    starts at each x where vertical rules are drawn. Within a column, one cell ends and the next
    begins where a horizontal rule of that column is drawn, or where two pieces of its vertical
    rule meet end to end and both are taller than a line of text. On some pages the horizontal rule
    between two rows is missing; on others the vertical rule is drawn in pieces one text line tall,
    or with gaps, and the ends of such pieces are no boundary.
    The cell ends at the nearest vertical rule to its right that runs beside it.
    """
    horizontal, vertical = [], []
    for d in page.get_drawings():
        r = d["rect"]
        if r.height < RULE and r.width > 15:
            horizontal.append((round(r.x0, 1), round(r.y0, 1)))
        elif r.width < RULE and r.height > 8:
            vertical.append((round(r.x0, 1), round(r.y0, 1), round(r.y1, 1)))
    vertical = sorted(set(vertical))
    cells = []
    for x in sorted({v[0] for v in vertical}):
        pieces = sorted((y0, y1) for vx, y0, y1 in vertical if vx == x)
        bounds = {pieces[0][0], max(y1 for _, y1 in pieces)}
        bounds |= {y for hx, y in horizontal if abs(hx - x) < EDGE}
        merged = []
        for y in sorted(bounds):
            if not merged or y - merged[-1] > EDGE:
                merged.append(y)
        for top, bottom in zip(merged, merged[1:]):
            if not any(min(y1, bottom) - max(y0, top) > EDGE for y0, y1 in pieces):
                continue  # a gap between two tables
            beside = [vx for vx, vy0, vy1 in vertical if vx > x + EDGE and min(vy1, bottom) - max(vy0, top) > EDGE]
            if beside:
                cells.append((x, top, min(beside), bottom))
    return sorted(cells, key=lambda c: (c[1], c[0]))


def cell_texts(page, cells):
    """The text of each cell, with line breaks. Words on the same line are read left to right."""
    words = {}
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        cx, cy = x0 + 1, (y0 + y1) / 2
        for i, (a, top, b, bottom) in enumerate(cells):
            if a - EDGE <= cx < b and top <= cy < bottom:
                words.setdefault(i, []).append((y0, x0, normalise(word)))
                break
    texts = {}
    for i, found in words.items():
        found.sort()
        lines, last_y = [], None
        for y, x, w in found:
            if last_y is None or y - last_y > SAME_LINE:
                lines.append([])
                last_y = y
            lines[-1].append((x, w))
        texts[i] = replace_printed("\n".join(" ".join(w for _, w in sorted(line)) for line in lines))
    return texts


def years_of(stage, digits):
    if stage == "EI":
        return []
    if digits in YEAR_BLOCKS:
        return YEAR_BLOCKS[digits]
    year = int(digits)
    if not 1 <= year <= 9:
        sys.exit(f"unexpected year digits {digits}")
    return [year]


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    pages = [normalise(p.get_text()) for p in doc]
    for pno, text in enumerate(pages, start=1):
        for m in LOOSE_CODE.finditer(text):
            printed = m.group(1)
            if not STRICT_CODE.fullmatch(printed) and printed not in PRINTED_CODE:
                sys.exit(f"page {pno}: code printed in an unknown irregular form: {printed}")
    pages = [replace_printed(text) for text in pages]
    plain, hyphenated = lexicon(pages)

    occurrences, decisions, attribute_hyphens = {}, [], []
    example_mentions, shared_texts, continued, odd_rows = Counter(), [], [], []
    last = None  # the last objective read: (code, occurrence), to receive a continuation
    for pno, page in enumerate(doc, start=1):
        cells = grid(page)
        texts = cell_texts(page, cells)
        holders = [i for i in sorted(texts, key=lambda i: (cells[i][1], cells[i][0])) if CODE.search(texts[i])]
        if pno in EXAMPLE_PAGES:
            example_mentions[pno] += sum(len(CODE.findall(pages[pno - 1])) for _ in [0])
            continue
        if not holders:
            continue
        # A cell with text and no code, above the first cell with codes and in its column, continues
        # the last objective of the previous page.
        first = cells[holders[0]]
        for i in sorted(texts, key=lambda i: cells[i][1]):
            c = cells[i]
            if (i not in holders and abs(c[0] - first[0]) < EDGE and c[3] <= first[1] + EDGE and last
                    and last[1]["parts"][0] == "EF" and not texts[i].isupper()):
                code, occurrence = last
                occurrence["text"] = join_lines(occurrence["raw"] + "\n" + texts[i], plain, hyphenated, decisions, f"{code} p{pno}")
                continued.append({"code": code, "from_page": occurrence["page"], "to_page": pno})
        for i in holders:
            x0, top, x1, bottom = cells[i]
            raw = texts[i]
            shared = SHARED.search(raw)
            if shared:
                raw = raw[:shared.start()] + "(" + raw[shared.end():]  # keep the second code; the first is added below
            matches = list(CODE.finditer(raw))
            lead = raw[:matches[0].start()].strip()
            stage, _, subject = matches[0].group(1), matches[0].group(2), matches[0].group(3)
            # the other cells of the row: those that overlap this one vertically
            row = sorted((cells[j][0], j) for j in texts
                         if j != i and min(cells[j][3], bottom) - max(cells[j][1], top) > 0.5 * (bottom - top))
            attributes = {}
            if stage == "EF":
                roles = [r for r in LAYOUT[subject] if r != "objectives"]
                others = [j for _, j in row if not CODE.search(texts[j])]
                if len(others) != len(roles):
                    odd_rows.append({"code": "".join(matches[0].groups()), "page": pno, "cells_found": len(others), "cells_expected": len(roles)})
                else:
                    left = [j for j in others if cells[j][0] < x0]
                    right = [j for j in others if cells[j][0] > x0]
                    for role, j in zip(roles, left + right):
                        attributes[role] = join_lines(texts[j], plain, hyphenated, attribute_hyphens, f"{role} p{pno}")
            if lead and last and not CODE.search(lead):
                code, occurrence = last   # the end of the previous objective, printed before this code
                occurrence["raw"] += "\n" + lead
                occurrence["text"] = join_lines(occurrence["raw"], plain, hyphenated, decisions, f"{code} p{pno}")
                continued.append({"code": code, "from_page": occurrence["page"], "to_page": pno})
            for m, nxt in zip(matches, matches[1:] + [None]):
                parts = m.groups()
                code = "".join(parts)
                piece = raw[m.end():nxt.start() if nxt else len(raw)]
                text = join_lines(piece, plain, hyphenated, decisions, f"{code} p{pno}")
                if not text:
                    sys.exit(f"{code} on page {pno}: empty text")
                occurrence = {"page": pno, "text": text, "raw": piece, "parts": parts, "row": attributes}
                occurrences.setdefault(code, []).append(occurrence)
                last = (code, occurrence)
                if shared and m is matches[0]:
                    first_code = re.fullmatch(r"(E[IF])(\d{2})([A-Z]{2})(\d{2,3})([A-Z]?)(\*?)", shared.group(1))
                    occurrences.setdefault(shared.group(1), []).append(dict(occurrence, parts=first_code.groups()))
                    shared_texts.append({"codes": [shared.group(1), code], "page": pno})

    printed_of = {code: printed for printed, (code, _) in PRINTED_CODE.items()}
    items = []
    for code in sorted(occurrences):
        found = occurrences[code]
        texts = {re.sub(r"\W+", "", o["text"]).lower() for o in found}
        stage, digits, subject, sequence, letter, star = found[-1]["parts"]
        if subject not in (EI_FIELDS if stage == "EI" else set(LAYOUT)):
            sys.exit(f"{code}: unknown subject or field {subject}")
        items.append({
            "key": f"{FRAMEWORK}/{code}",
            "code": code,
            "printed_code": printed_of.get(code),
            "base_code": f"{stage}{digits}{subject}{sequence}",
            "unfolding_letter": letter or None,
            "created_for_this_curriculum": bool(star),
            "type": "objetivo_de_aprendizagem" if stage == "EI" else "habilidade",
            "text": found[-1]["text"],
            "stage": stage,
            "years": years_of(stage, digits),
            "age_group": digits if stage == "EI" else None,
            "subject": subject,
            "sequence": int(sequence),
            "pdf_page": found[-1]["page"],
            "pages": [o["page"] for o in found],
            "texts_differ_between_occurrences": len(texts) > 1,
            "row": found[-1]["row"],
            "rows": [o["row"] for o in found] if len(found) > 1 else None,
        })

    in_text_layer = Counter()
    for pno, text in enumerate(pages, start=1):
        if pno in EXAMPLE_PAGES:
            continue
        for m in CODE.finditer(text):
            in_text_layer["".join(m.groups())] += 1
        for m in SHARED.finditer(text):
            in_text_layer[m.group(1)] += 1
    missing = sorted(set(in_text_layer) - set(occurrences))
    fields = {}
    for field, name in FIELD_NAMES.items():
        wanted = re.sub(r"\s+", " ", name).lower()
        found_on = [p for p in FIELD_PAGES if wanted in re.sub(r"\s+", " ", pages[p - 1]).lower()]
        if not found_on:
            sys.exit(f"field of experience {field}: name not found on pages {FIELD_PAGES.start}-{FIELD_PAGES.stop - 1}")
        fields[field] = {"name": name, "pdf_page": found_on[-1]}
    output = {
        "framework": FRAMEWORK,
        "title": "Currículo Paulista: etapas da Educação Infantil e do Ensino Fundamental",
        "source": {"file": f"sources/br-sp/{SOURCE.name}", "sha256": real, "url": URL},
        "extractor": "extract_tables.py 0.2",
        "counts": {"objectives": len(items), "ei": sum(1 for i in items if i["stage"] == "EI"),
                   "ef": sum(1 for i in items if i["stage"] == "EF"),
                   "unfolded": sum(1 for i in items if i["unfolding_letter"]),
                   "created": sum(1 for i in items if i["created_for_this_curriculum"])},
        "review": {
            "codes_in_text_layer_not_extracted": missing,
            "occurrence_count_mismatch": sorted(c for c in occurrences if len(occurrences[c]) != in_text_layer[c]),
            "codes_with_differing_texts": [i["code"] for i in items if i["texts_differ_between_occurrences"]],
            "example_pages": {str(p): why for p, why in EXAMPLE_PAGES.items()},
            "codes_printed_in_irregular_form": {printed: {"read_as": code, "checked": where} for printed, (code, where) in PRINTED_CODE.items()},
            "two_codes_sharing_one_text": shared_texts,
            "objectives_continued_from_another_cell": continued,
            "rows_with_an_unexpected_number_of_cells": odd_rows,
            "texts_not_ending_in_a_full_stop": [i["code"] for i in items if not i["text"].rstrip().endswith(FULL_STOPS)],
            "ensino_fundamental_objectives_without_row_cells": [i["code"] for i in items if i["stage"] == "EF" and not i["row"]],
        },
        "hyphenation": decisions,
        "hyphenation_in_other_cells": attribute_hyphens,
        "fields_of_experience": fields,
        "items": items,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    r = output["review"]
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"not extracted: {len(missing)} {missing[:12]} | count mismatch: {len(r['occurrence_count_mismatch'])} | differing texts: "
          f"{len(r['codes_with_differing_texts'])} | shared texts: {len(shared_texts)} | continued: {len(continued)} | "
          f"odd rows: {len(odd_rows)} | EF without row cells: {len(r['ensino_fundamental_objectives_without_row_cells'])} | "
          f"no full stop: {len(r['texts_not_ending_in_a_full_stop'])} | hyphens without evidence: {len(decisions)}")


if __name__ == "__main__":
    main()
