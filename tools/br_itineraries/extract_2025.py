"""Extracts the annex of Resolução CNE/CEB nº 4/2025: national parameters for the formative itineraries.

Run from the repository root:  python -P tools/br_itineraries/extract_2025.py

Input   sources/br-itinerarios/rceb004_25.pdf  (official source; its hash is checked)
Output  data/br/parametros-itinerarios-2025.json

Rules. Those of tools/br_bncc/METHOD.md. Particular to this document:

- The annex has five parts, each under a heading in bold capitals: the common competences, and the
  specific learning objectives of each of the four areas of knowledge.
- A common competence is a numbered paragraph.
- In an area, a numbered paragraph in bold is a specific learning objective. The line "Demonstrando
  a capacidade de:" follows it, and then the skills that show it, one paragraph each, not numbered.
- A skill ends at a line that ends in ";", "; e" or a full stop. That list punctuation is not part
  of its text; a full stop is. Neither is an "e" printed before the last skill of a list.
- The document gives no codes. The key of an item is its place: area, number of the objective and
  order of the skill under it.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "br_sp"))
from extract_tables import FULL_STOPS, join_lines, lexicon, normalise  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "parametros-itinerarios-2025"
SOURCE = ROOT / "sources" / "br-itinerarios" / "rceb004_25.pdf"
SHA256 = "a5106772cf840e0fc852c50ed0e5c59d33af8c59c43bfd396d63b23325c508cb"  # sources/br-itinerarios/README.md
URL = "https://www.gov.br/mec/pt-br/cne/2025/maio-2025/rceb004_25.pdf"
OUTPUT = ROOT / "data" / "br" / f"{FRAMEWORK}.json"

AREAS = {"LINGUAGENS": "LGG", "MATEMÁTICA": "MAT", "CIÊNCIAS DA NATUREZA": "CNT", "CIÊNCIAS HUMANAS": "CHS"}
COMMON = "COMPETÊNCIAS COMUNS"
SPECIFIC = "OBJETIVOS DE APRENDIZAGEM ESPECÍFICOS"
MARKER = "Demonstrando a capacidade de:"
NUMBERED = re.compile(r"(\d+)\.\s+")
END_OF_SKILL = re.compile(r"(;\s*e|;|\.)$")
EXPECTED_COMMON = 10
# A compound adjective broken at the end of a line and printed nowhere else in the document. The
# hyphen is kept: the joined form is not a word.
READ_AS = {"acadêmicocientíficas": "acadêmico-científicas"}


def lines_of(page):
    """The lines of a page, top to bottom, as (text, bold, size). The running header is left out."""
    found = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans or all("Times" not in s["font"] for s in spans):
                continue
            text = normalise(re.sub(r"\s+", " ", "".join(s["text"] for s in line["spans"])).strip())
            found.append((round(line["bbox"][1], 1), round(line["bbox"][0], 1), text,
                          all("Bold" in s["font"] for s in spans), round(spans[0]["size"])))
    found.sort()
    merged = []
    for y, x, text, bold, size in found:      # pieces of one printed line
        if merged and abs(merged[-1][0] - y) < 2.5:
            merged[-1] = (merged[-1][0], merged[-1][1] + " " + text, merged[-1][2] and bold, merged[-1][3])
        else:
            merged.append((y, text, bold, size))
    return [(text, bold, size) for _, text, bold, size in merged]


def main():
    import pymupdf

    real = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if real != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")
    doc = pymupdf.open(SOURCE)
    pages = [normalise(p.get_text()) for p in doc]
    plain, hyphenated = lexicon(pages)
    start = next(n for n, t in enumerate(pages) if re.search(r"^ANEXO\s*$", t, re.M))

    decisions = []
    competences, objectives = [], []
    part, heading, current, skill, awaiting = None, [], None, None, False

    def close_skill(pno):
        nonlocal skill
        if skill:
            text = join_lines("\n".join(skill["lines"]), plain, hyphenated, decisions, skill["key"])
            ending = END_OF_SKILL.search(text)
            if not ending:
                sys.exit(f"{skill['key']} (page {pno}): the skill does not end in ';', '; e' or a full stop: {text[-60:]!r}")
            text = text if ending.group(1) == "." else text[:ending.start()].rstrip() + "."
            text = re.sub(r"^e\s+(?=[A-ZÀ-Ú])", "", text)
            for joined, compound in READ_AS.items():
                text = text.replace(joined, compound)
            skill["text"] = text
            del skill["lines"]
            objectives.append(skill)
            skill = None

    for pno in range(start + 1, len(doc) + 1):
        for text, bold, size in lines_of(doc[pno - 1]):
            if bold and text.isupper():      # heading of a part, possibly on several lines
                close_skill(pno)
                heading.append(text)
                whole = " ".join(heading)
                if COMMON in whole:
                    part = "common"
                elif SPECIFIC in whole:
                    area = [code for name, code in AREAS.items() if name in whole]
                    part = area[0] if area else part
                current, awaiting = None, False
                continue
            heading = []
            if part is None:
                continue
            numbered = NUMBERED.match(text)
            if part == "common":
                if numbered and int(numbered.group(1)) == len([c for c in competences if c["scope"] == "common"]) + 1:
                    current = {"key": f"{FRAMEWORK}/cc/{numbered.group(1)}", "scope": "common", "area": None,
                               "number": int(numbered.group(1)), "pdf_page": pno, "lines": [text[numbered.end():]]}
                    competences.append(current)
                elif current:
                    current["lines"].append(text)
                continue
            if bold and numbered and not awaiting and (skill is None or END_OF_SKILL.search(skill["lines"][-1])):
                close_skill(pno)
                n = int(numbered.group(1))
                if n != len([c for c in competences if c["scope"] == part]) + 1:
                    sys.exit(f"page {pno}: objective {n} of {part} out of order")
                current = {"key": f"{FRAMEWORK}/oa/em-{part.lower()}/{n}", "scope": part, "area": part, "number": n,
                           "pdf_page": pno, "lines": [text[numbered.end():]], "skills": 0}
                competences.append(current)
                awaiting = True
            elif awaiting and bold:
                if text == MARKER:
                    awaiting = False
                else:
                    current["lines"].append(text)
            elif current is None or awaiting:
                sys.exit(f"page {pno}: text out of place in {part}: {text[:60]!r}")
            else:
                if skill and END_OF_SKILL.search(skill["lines"][-1]):
                    close_skill(pno)
                if skill is None:
                    current["skills"] += 1
                    skill = {"key": f"{current['key']}/{current['skills']}", "type": "habilidade", "stage": "EM",
                             "area": part, "competence": current["key"], "sequence": current["skills"], "pdf_page": pno,
                             "lines": []}
                skill["lines"].append(text)
    close_skill(len(doc))

    for c in competences:
        c["text"] = join_lines("\n".join(c.pop("lines")), plain, hyphenated, decisions, c["key"])
        if not c["text"].endswith(FULL_STOPS):
            sys.exit(f"{c['key']}: the text does not end in a full stop")
    common = [c for c in competences if c["scope"] == "common"]
    if len(common) != EXPECTED_COMMON:
        sys.exit(f"{len(common)} common competences, expected {EXPECTED_COMMON}")
    by_area = {a: sum(1 for c in competences if c["scope"] == a) for a in AREAS.values()}
    if not all(by_area.values()) or any(c.get("skills") == 0 for c in competences):
        sys.exit(f"objectives by area: {by_area}; or an objective with no skill")

    opening = re.sub(r"\s+", " ", pages[0])
    whole = re.sub(r"\s+", " ", " ".join(pages))
    head = re.search(r"RESOLUÇÃO CNE/CEB Nº (?P<number>\d+), DE (?P<day>\d{1,2}) DE MAIO DE (?P<year>\d{4}) \(\*\) "
                     r"(?P<summary>Institui .+?\.) A PRESIDENTA", opening)
    gazette = re.search(r"\(\*\) Resolução CNE/CEB 4/2025\. Diário Oficial da União, Brasília, (?P<d>\d{1,2}) de maio de "
                        r"(?P<y>\d{4}), Seção (?P<section>\d+), p\. (?P<page>\d+)\.", whole)
    if not head or not gazette:
        sys.exit("the identification of the act was not found as expected")
    act = {"key": "ato/BR-RES-CNE-CEB-4-2025", "identifier": "BR-RES-CNE-CEB-4-2025",
           "title": f"Resolução CNE/CEB nº {head['number']}, de {head['day']} de maio de {head['year']}",
           "summary": head["summary"], "act_date": f"{head['year']}-05-{int(head['day']):02d}",
           "gazette_date": f"{gazette['y']}-05-{int(gazette['d']):02d}", "gazette_section": int(gazette["section"]),
           "gazette_page": gazette["page"]}

    output = {
        "framework": FRAMEWORK,
        "title": "Parâmetros Nacionais para a Oferta dos Itinerários Formativos de Aprofundamento no Ensino Médio",
        "source": {"file": f"sources/br-itinerarios/{SOURCE.name}", "sha256": real, "url": URL},
        "complements": "bncc-2018",
        "act": act,
        "extractor": "extract_2025.py 0.1",
        "counts": {"common_competences": len(common), "specific_learning_objectives": by_area,
                   "skills": {a: sum(1 for o in objectives if o["area"] == a) for a in AREAS.values()}},
        "hyphenation": decisions,
        "words_read_as_declared": READ_AS,
        "competences": competences,
        "objectives": objectives,
    }
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{FRAMEWORK}: {output['counts']} -> {OUTPUT.relative_to(ROOT)}")
    print(f"hyphens without evidence: {len(decisions)} | act: {act['title']}, DOU {act['gazette_date']} p. {act['gazette_page']}")


if __name__ == "__main__":
    main()
