"""Extracts the skills of the formative itineraries of Ensino Médio from Portaria MEC nº 1.432/2018.

Run from the repository root:  python -P tools/br_itineraries/extract.py

Input   sources/br-itinerarios/Portaria-MEC-1432-2018-12-28.pdf
        (the act with the pages of the Diário Oficial that print its tables; its hash is checked)
Output  data/br/referenciais-itinerarios-2018.json

Rules. Those of tools/br_bncc/METHOD.md: what the page prints is what the data carries; nothing is
typed by hand; the extractor fails instead of guessing. Particular to this document:

- Table 1 lists the skills associated with the general competences of the BNCC; Table 2, the
  skills specific to each area of knowledge and to technical and professional education.
- Both tables are read from the pages of the Diário Oficial, by the position of each word. The
  columns are those of the vertical rules drawn on the page; the first holds the structuring axis.
- A code is printed as "(EMIFCG01)"; in Table 2 the gazette spaces its letters, "( E M I F LG G 0 1 )".
  A skill is the text from its code to the next code of the same column.
- The axis of a skill is the last one named in the first column at or above its code.
- In Table 1, a line in capitals that opens with "HABILIDADES RELACIONADAS" heads the skills of an
  axis. It is kept as `heading`, not as text of a skill.
- The header of each column of Table 2 names the itinerary its skills belong to.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "br_sp"))
from extract_tables import FULL_STOPS, SAME_LINE, join_lines, lexicon, normalise  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "referenciais-itinerarios-2018"
SOURCE = ROOT / "sources" / "br-itinerarios" / "Portaria-MEC-1432-2018-12-28.pdf"
SHA256 = "f76907f5a7d8328dd9c372099fe1603f679ada52ded1ff70e1df651fe1979558"  # sources/br-itinerarios/README.md
URL = "https://abmes.org.br/public/arquivos/legislacoes/Portaria-MEC-1432-2018-12-28.pdf"
OUTPUT = ROOT / "data" / "br" / f"{FRAMEWORK}.json"

SPACED_CODE = re.compile(r"\(\s*E\s*M\s*I\s*F\s*((?:[A-Z]\s*){2,3})((?:\d\s*){2})\)")
SCOPES = ("CG", "LGG", "MAT", "CNT", "CHS", "FTP")
AREAS = ("LGG", "MAT", "CNT", "CHS")
EXPECTED_PER_SCOPE = 12
# Compound words broken at the end of a line and printed nowhere else in the act. The hyphen is kept:
# the Currículo Paulista, which quotes these skills, prints both words whole inside a line
# (PDF pages 206 and 252 of its Ensino Médio volume).
# The last entry is a misprint of the gazette, read as the word (EMIFLGG06, PDF page 7).
READ_AS = {"lugarcomum": "lugar-comum", "situaçãoproblema": "situação-problema", "esterDeotipia": "estereotipia"}
EDGE = 3.0


def page_lines(page, top, bottom, columns):
    """The lines of each column between two heights, as {column: [(y, text)]}."""
    words = {}
    for x0, y0, x1, y1, word, *_ in page.get_text("words"):
        cy = (y0 + y1) / 2
        if not top <= cy < bottom or word == ".":
            continue
        for n, (a, b) in enumerate(zip(columns, columns[1:])):
            if a - EDGE <= x0 + 1 < b - EDGE or (n == len(columns) - 2 and x0 + 1 >= a - EDGE):
                words.setdefault(n, []).append((y0, x0, normalise(word)))
                break
    lines = {}
    for n, found in words.items():
        found.sort()
        rows, last_y = [], None
        for y, x, w in found:
            if last_y is None or y - last_y > SAME_LINE:
                rows.append((y, []))
                last_y = y
            rows[-1][1].append((x, w))
        lines[n] = [(y, " ".join(w for _, w in sorted(r))) for y, r in rows]
    return lines


def rules(page):
    horizontal, vertical = [], []
    for d in page.get_drawings():
        r = d["rect"]
        if r.height < 2 and r.width > 600:
            horizontal.append(round(r.y0, 1))
        elif r.width < 2 and r.height > 20:
            vertical.append((round(r.x0), round(r.y0, 1), round(r.y1, 1)))
    return sorted(set(horizontal)), vertical


def title_y(page, number):
    words = page.get_text("words")
    for a, b in zip(words, words[1:]):
        if a[4] == "Tabela" and b[4] == f"{number}:":
            return a[1]
    return None


def read(stream, scope_of_column, axes, plain, hyphenated, decisions):
    """Splits the lines of one column into skills. `stream` is [(page, y, text)]."""
    items, current, heading = [], None, None
    for page, y, text in stream:
        text = SPACED_CODE.sub(lambda m: "(EMIF" + re.sub(r"\s", "", m.group(1) + m.group(2)) + ")", text)
        m = re.match(r"\(EMIF([A-Z]{2,3})(\d{2})\)\s*", text)
        if m:
            scope, number = m.groups()
            if scope not in SCOPES or (scope_of_column and scope != scope_of_column):
                sys.exit(f"page {page}: unexpected code EMIF{scope}{number} in the column of {scope_of_column}")
            axis = [name for (p, ay, name) in axes if (p, ay) <= (page, y + EDGE)]
            if not axis:
                sys.exit(f"EMIF{scope}{number}: no axis above it")
            current = {"code": f"EMIF{scope}{number}", "scope": scope, "number": int(number), "axis": axis[-1],
                       "heading": heading, "pdf_page": page, "lines": [text[m.end():]]}
            items.append(current)
        elif text.isupper() and text.startswith("HABILIDADES RELACIONADAS"):
            heading, current = text.rstrip(":"), None
        elif current is None and heading and text.isupper():
            heading += " " + text.rstrip(":")      # a heading that takes two lines
        elif current is None:
            sys.exit(f"page {page}: text before the first code of a column: {text!r}")
        else:
            current["lines"].append(text)
    for item in items:
        item["text"] = join_lines("\n".join(item.pop("lines")), plain, hyphenated, decisions, item["code"])
        for joined, compound in READ_AS.items():
            item["text"] = item["text"].replace(joined, compound)
    return items


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    plain, hyphenated = lexicon([normalise(p.get_text()) for p in doc])

    first = next(n for n, p in enumerate(doc) if title_y(p, 1) is not None)
    page = doc[first]
    y1, y2 = title_y(page, 1), title_y(page, 2)
    horizontal, vertical = rules(page)
    columns = sorted({x for x, a, _ in vertical if a > y2})      # the rules of Table 2
    if len(columns) != 7:
        sys.exit(f"page {first + 1}: {len(columns)} vertical rules, expected 7")

    # Table 1: header between the first two rules under its title; body down to the title of Table 2.
    under = [y for y in horizontal if y1 < y < y2]
    body = page_lines(page, under[1], y2 - EDGE, [columns[0], columns[1], columns[-1]])
    axes1 = axis_names([(first + 1, y, t) for y, t in body.get(0, [])])
    table1 = [(first + 1, y, t) for y, t in body.get(1, [])]

    # Table 2: header between the first two rules under its title; body wherever the inner rules run.
    under = [y for y in horizontal if y > y2]
    header = page_lines(page, under[0], under[1], columns)
    itineraries = {n: " ".join(t for _, t in header[n]) for n in range(1, 6)}
    streams, axis_lines = {n: [] for n in range(1, 6)}, []
    for pno in range(first, len(doc)):
        page = doc[pno]
        _, vertical = rules(page)
        inner = [(a, b) for x, a, b in vertical if abs(x - columns[2]) < 2 and (pno > first or a >= under[1] - EDGE)]
        if not inner:
            break
        top, bottom = min(a for a, _ in inner), max(b for _, b in inner)
        lines = page_lines(page, top, bottom, columns)
        axis_lines += [(pno + 1, y, t) for y, t in lines.get(0, [])]
        for n in streams:
            streams[n] += [(pno + 1, y, t) for y, t in lines.get(n, [])]
    axes2 = axis_names(axis_lines)

    decisions = []
    items = read(table1, "CG", axes1, plain, hyphenated, decisions)
    scopes = {}
    for n, stream in streams.items():
        found = read(stream, None, axes2, plain, hyphenated, decisions)
        scope = {i["scope"] for i in found}
        if len(scope) != 1:
            sys.exit(f"column {n}: codes of {sorted(scope)}")
        scopes[scope.pop()] = itineraries[n]
        items += found

    counts = Counter(i["scope"] for i in items)
    if set(counts) != set(SCOPES) or any(n != EXPECTED_PER_SCOPE for n in counts.values()):
        sys.exit(f"skills per scope: {dict(counts)}; expected {EXPECTED_PER_SCOPE} of each of {SCOPES}")
    for scope in SCOPES:
        numbers = [i["number"] for i in items if i["scope"] == scope]
        if numbers != list(range(1, EXPECTED_PER_SCOPE + 1)):
            sys.exit(f"{scope}: numbers out of order: {numbers}")
    axes = sorted({i["axis"] for i in items})
    if len(axes) != 4 or {name for _, _, name in axes1} != {name for _, _, name in axes2}:
        sys.exit(f"axes: {axes}")

    # the act, as its first and last pages of text print it
    opening = re.sub(r"\s+", " ", doc[0].get_text())
    closing = " ".join(re.sub(r"\s+", " ", doc[n].get_text()) for n in range(first))
    head = re.search(r"PORTARIA Nº (?P<number>[\d.]+), DE (?P<day>\d{1,2}) DE DEZEMBRO DE (?P<year>\d{4}) \(\*\) "
                     r"(?P<summary>Estabelece .+?\.) O MINISTRO", opening)
    gazette = re.search(r"\(DOU nº (?P<issue>\d+), (?P<d>\d{2})\.(?P<m>\d{2})\.(?P<y>\d{4}), Seção (?P<section>\d+), p\.\s?(?P<page>\d+)\)", closing)
    if not head or not gazette or head["number"] != "1.432":
        sys.exit("the identification of the act was not found as expected")
    act = {"key": "ato/BR-POR-MEC-1432-2018", "identifier": "BR-POR-MEC-1432-2018",
           "title": f"Portaria MEC nº {head['number']}, de {head['day']} de dezembro de {head['year']}",
           "summary": head["summary"], "act_date": f"{head['year']}-12-{int(head['day']):02d}",
           "gazette_date": f"{gazette['y']}-{gazette['m']}-{gazette['d']}", "gazette_issue": int(gazette["issue"]),
           "gazette_section": int(gazette["section"]), "gazette_page": gazette["page"]}

    objectives = [{"key": f"{FRAMEWORK}/{i['code']}", "code": i["code"], "type": "habilidade", "text": i["text"],
                   "stage": "EM", "scope": i["scope"], "area": i["scope"] if i["scope"] in AREAS else None,
                   "sequence": i["number"], "axis": i["axis"], "heading": i["heading"],
                   "itinerary": scopes.get(i["scope"]), "pdf_page": i["pdf_page"]} for i in items]
    output = {
        "framework": FRAMEWORK,
        "title": "Referenciais Curriculares para a Elaboração de Itinerários Formativos",
        "source": {"file": f"sources/br-itinerarios/{SOURCE.name}", "sha256": real, "url": URL},
        "complements": "bncc-2018",
        "act": act,
        "extractor": "extract.py 0.1",
        "counts": {"objectives": len(objectives), "by_scope": dict(counts), "by_axis": dict(Counter(i["axis"] for i in items))},
        "review": {"texts_not_ending_in_a_full_stop": [o["code"] for o in objectives if not o["text"].endswith(FULL_STOPS)]},
        "hyphenation": decisions,
        "words_read_as_declared": READ_AS,
        "axes": axes,
        "itineraries": scopes,
        "objectives": objectives,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"itineraries: {scopes}")
    print(f"no full stop: {output['review']['texts_not_ending_in_a_full_stop']} | hyphens without evidence: {len(decisions)}")


def axis_names(lines):
    """The axes named in the first column, as [(page, y, name)]: lines one under the other are one name."""
    names = []
    for page, y, text in lines:
        if names and names[-1][0] == page and y - names[-1][3] < 12:
            names[-1] = (page, names[-1][1], names[-1][2] + " " + text, y)
        else:
            names.append((page, y, text, y))
    return [(page, y, name) for page, y, name, _ in names]


if __name__ == "__main__":
    main()
