"""Extracts the skills and learning objectives of the BNCC (final version).

Usage:
    python -P tools/br_bncc/extract_codes.py

(-P and not -I: reading the PDF uses the pymupdf installed in the user's site-packages.)

Input: sources/br-bncc/BNCC_EI_EF_110518_versaofinal_site.pdf (official source; the hash
is checked against the manifest before extracting). pymupdf reads the official source
despite its broken xref table, so the extraction does not depend on the repaired copy.

Output: data/br/bncc-2018-codes.json, one entry per code, with identity framework + code
(bncc-2018/EF03LP01). Running again over the same PDF yields the same file, byte for byte.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION = "0.3"  # 0.3 = identity framework + code
ROOT = Path(__file__).resolve().parents[2]
FRAMEWORK = "bncc-2018"
SOURCE = ROOT / "sources" / "br-bncc" / "BNCC_EI_EF_110518_versaofinal_site.pdf"
SHA256 = "ad623d7b33986a4e87e1441a4e675064cd30db3650b86a75caefa476e802272b"  # sources/br-bncc/README.md
URL = "http://basenacionalcomum.mec.gov.br/images/BNCC_EI_EF_110518_versaofinal_site.pdf"
OUTPUT = ROOT / "data" / "br" / f"{FRAMEWORK}-codes.json"

RE_CODE = re.compile(r"^\s*\((E[IFM])(\d{2})([A-Z]{2,3})(\d{2,3})\)\s*")
RE_CODE_ANY = re.compile(r"\((E[IFM]\d{2}[A-Z]{2,3}\d{2,3})\)")

STAGES = {"EI": "Educação Infantil", "EF": "Ensino Fundamental", "EM": "Ensino Médio"}
EI_AGE_RANGES = {
    "01": "bebês (zero a 1 ano e 6 meses)",
    "02": "crianças bem pequenas (1 ano e 7 meses a 3 anos e 11 meses)",
    "03": "crianças pequenas (4 anos a 5 anos e 11 meses)",
}
EI_FIELDS = {
    "EO": "O eu, o outro e o nós",
    "CG": "Corpo, gestos e movimentos",
    "TS": "Traços, sons, cores e formas",
    "EF": "Escuta, fala, pensamento e imaginação",
    "ET": "Espaços, tempos, quantidades, relações e transformações",
}
EF_SUBJECTS = {
    "LP": "Língua Portuguesa", "AR": "Arte", "EF": "Educação Física", "LI": "Língua Inglesa",
    "MA": "Matemática", "CI": "Ciências", "GE": "Geografia", "HI": "História", "ER": "Ensino Religioso",
}
EM_AREAS = {
    "LGG": "Linguagens e suas Tecnologias", "LP": "Língua Portuguesa",
    "MAT": "Matemática e suas Tecnologias", "CNT": "Ciências da Natureza e suas Tecnologias",
    "CHS": "Ciências Humanas e Sociais Aplicadas",
}


def clean(t):
    t = re.sub(r"-\s*\n\s*-?", "-", t)  # "fonema- / -grafema" and "gráfico- / visuais": compounds
    t = re.sub(r"\s*\n\s*", " ", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def years_of(stage, dd):
    if stage == "EF":
        a, b = int(dd[0]), int(dd[1])
        return list(range(a, b + 1)) if a and b > a else [int(dd)]
    if stage == "EM":
        return [1, 2, 3]
    return []


def main():
    import pymupdf

    actual = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    if actual != SHA256:
        sys.exit(f"sha256 of {SOURCE.name} does not match the manifest")

    occurrences = {}
    for i, page in enumerate(pymupdf.open(SOURCE), start=1):
        for block in page.get_text("blocks"):
            m = RE_CODE.match(block[4])
            if not m:
                continue
            if len(RE_CODE_ANY.findall(block[4])) > 1:
                sys.exit(f"block with more than one code on page {i}")
            # The last occurrence wins: the introductory pages repeat codes as examples.
            occurrences[m[1] + m[2] + m[3] + m[4]] = (m, clean(block[4][m.end():]), i)

    items = []
    for code in sorted(occurrences):
        m, text, page = occurrences[code]
        stage, dd, abbrev, seq = m[1], m[2], m[3], m[4]
        table = EI_FIELDS if stage == "EI" else EF_SUBJECTS if stage == "EF" else EM_AREAS
        if abbrev not in table:
            sys.exit(f"unknown abbreviation in {code}")
        items.append({
            "key": f"{FRAMEWORK}/{code}",
            "code": code,
            "framework": FRAMEWORK,
            "type": "objetivo_de_aprendizagem" if stage == "EI" else "habilidade",
            "citation": f"BNCC, {code}",
            "text": text,
            "status": "vigente",
            "stage": STAGES[stage],
            "years": years_of(stage, dd),
            "age_range": EI_AGE_RANGES.get(dd) if stage == "EI" else None,
            "subject": table[abbrev],
            "sequence": int(seq),
            "pdf_page": page,
        })

    output = {
        "framework": FRAMEWORK,
        "title": "Base Nacional Comum Curricular (versão final, EI, EF e EM)",
        "status": "vigente",
        "source": {"file": f"sources/br-bncc/{SOURCE.name}", "sha256": actual, "url": URL},
        "extractor": f"extract_codes.py {VERSION}",
        "items": items,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    per_stage = {}
    for it in items:
        per_stage[it["code"][:2]] = per_stage.get(it["code"][:2], 0) + 1
    print(f"{FRAMEWORK}: {len(items)} items {per_stage} -> {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
