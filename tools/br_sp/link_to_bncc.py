"""Links each objective of the Currículo Paulista, in its two volumes, to the BNCC skill it comes from.

Run from the repository root:  python -P tools/br_sp/link_to_bncc.py

Reads   data/br-sp/<framework>.json, for each framework of FRAMEWORKS
        data/br/bncc-2018.json, data/br/bncc-computacao-2022.json
Writes  data/br-sp/<framework>-links.json

The link is stated by the Currículo Paulista itself (PDF pages 29, 30, 159 and 190 of the first volume;
PDF page 49 of the Ensino Médio volume):

- the structure of the BNCC codes was kept so that the correlation can be observed;
- a letter after the number marks an objective unfolded from the BNCC skill of that number;
- an asterisk marks an objective created for this curriculum, with no correspondence in the BNCC;
- in Art and Physical Education, the digits that in the BNCC name a block of years name one year:
  the BNCC's EF15AR01 is printed as EF01AR01.

So the target is derived from the code, never guessed from the text. The texts are then compared
to say whether the objective repeats the BNCC skill or rewords it. Nothing here is curation.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "br-sp"
NATIONAL = ROOT / "data" / "br"
# Framework -> the national framework it derives from, and the stages of it that it covers.
FRAMEWORKS = {"curriculo-paulista-2019": ("bncc-2018", ("EI", "EF")),
              "curriculo-paulista-em-2020": ("bncc-2018", ("EM",)),
              "curriculo-paulista-digital-2025": ("bncc-computacao-2022", ("EI", "EF", "EM"))}

# Blocks of years of the BNCC, by subject (PDF pages 30, 159 and 190 of the Currículo Paulista).
BLOCKS = {
    "AR": {"15": range(1, 6), "69": range(6, 10)},
    "EF": {"12": range(1, 3), "35": range(3, 6), "67": range(6, 8), "89": range(8, 10)},
}


def comparable(text):
    """A text reduced to what makes two wordings the same: letters and digits, without case or accents of form."""
    text = unicodedata.normalize("NFKC", text).lower().replace("\u00ad", "")
    return re.sub(r"[^0-9a-zà-öø-ÿ]+", "", text)


def target_code(item, bncc):
    """The BNCC code an objective points to, and how the code says so."""
    if item.get("created_for_this_curriculum"):
        return None, "created"
    base = item["base_code"]
    how = "unfolded" if item["unfolding_letter"] else "same_code"
    if base in bncc:
        return base, how
    stage, digits, subject, sequence = base[:2], base[2:4], base[4:6], base[6:]
    for block, years in BLOCKS.get(subject, {}).items():
        if digits.isdigit() and int(digits) in years:
            candidate = f"{stage}{block}{subject}{sequence}"
            if candidate in bncc:
                return candidate, "unfolded_and_year_of_block" if item["unfolding_letter"] else "year_of_block"
    return None, "unmarked_without_counterpart"


def link(framework, national, stages):
    bncc = {o["code"]: o for o in json.loads((NATIONAL / f"{national}.json").read_text(encoding="utf-8"))["objectives"]}
    sp = json.loads((DATA / f"{framework}.json").read_text(encoding="utf-8"))
    output_path = DATA / f"{framework}-links.json"
    links, counts = [], Counter()
    for item in sp["objectives"]:
        code, how = target_code(item, bncc)
        link = {"objective": item["key"], "code": item["code"], "by_code": how, "bncc": None, "bncc_code": code,
                "text": None, "similarity": None}
        if code:
            target = bncc[code]
            a, b = comparable(item["text"]), comparable(target["text"])
            link["bncc"] = target["key"]
            link["similarity"] = round(SequenceMatcher(None, a, b).ratio(), 3)
            link["text"] = "identical" if a == b else "reworded"
        counts[(how, link["text"])] += 1
        links.append(link)

    covered = {l["bncc_code"] for l in links if l["bncc_code"]}
    in_scope = {c for c in bncc if c[:2] in stages}
    output = {
        "from": sp["framework"],
        "to": national,
        "rule": "target derived from the code, as the Currículo Paulista states; texts compared after removing case, spacing and punctuation",
        "counts": {f"{how} / {text or 'no target'}": n for (how, text), n in sorted(counts.items(), key=lambda kv: -kv[1])},
        "bncc_skills_with_no_objective_pointing_to_them": sorted(in_scope - covered),
        "links": links,
    }
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    total = len(links)
    print(f"{total} objectives -> {output_path.relative_to(ROOT)}")
    for label, n in output["counts"].items():
        print(f"  {n:5d}  {100 * n / total:5.1f}%  {label}")
    print(f"BNCC skills of {' and '.join(stages)} with no objective pointing to them: {len(output['bncc_skills_with_no_objective_pointing_to_them'])} of {len(in_scope)}")


def main():
    for framework, (national, stages) in FRAMEWORKS.items():
        link(framework, national, stages)
    return 0


if __name__ == "__main__":
    sys.exit(main())
