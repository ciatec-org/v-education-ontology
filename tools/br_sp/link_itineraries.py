"""Links the itinerary skills printed in the Currículo Paulista to those of Portaria MEC nº 1.432/2018.

Run from the repository root:  python -P tools/br_sp/link_itineraries.py

Reads   data/br-sp/curriculo-paulista-em-2020-itineraries.json, data/br/referenciais-itinerarios-2018.json
Writes  data/br-sp/curriculo-paulista-em-2020-itinerary-links.json

The Currículo Paulista prints the skills of the act under the codes of the act (PDF pages 197 and
200 of its Ensino Médio volume name the act as their source). The target is the skill of the same
code; the texts are compared as in link_to_bncc.py. Nothing here is curation.
"""
import json
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_to_bncc import comparable  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SP = ROOT / "data" / "br-sp" / "curriculo-paulista-em-2020-itineraries.json"
NATIONAL = ROOT / "data" / "br" / "referenciais-itinerarios-2018.json"
OUTPUT = ROOT / "data" / "br-sp" / "curriculo-paulista-em-2020-itinerary-links.json"


def main():
    sp = json.loads(SP.read_text(encoding="utf-8"))
    national = {o["code"]: o for o in json.loads(NATIONAL.read_text(encoding="utf-8"))["objectives"]}
    links, counts = [], Counter()
    for item in sp["items"]:
        if item["code"] not in national:
            sys.exit(f"{item['code']}: no skill of this code in the act")
        target = national[item["code"]]
        a, b = comparable(item["text"]), comparable(target["text"])
        text = "identical" if a == b else "reworded"
        counts[text] += 1
        links.append({"objective": item["key"], "code": item["code"], "by_code": "same_code", "target": target["key"],
                      "text": text, "similarity": round(SequenceMatcher(None, a, b).ratio(), 3)})
    reached = {l["code"] for l in links}
    output = {"from": sp["framework"], "to": "referenciais-itinerarios-2018",
              "rule": "target is the skill of the same code; texts compared after removing case, spacing and punctuation",
              "counts": dict(counts), "skills_of_the_act_with_no_skill_pointing_to_them": sorted(set(national) - reached),
              "links": links}
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(links)} skills -> {OUTPUT.relative_to(ROOT)} | {dict(counts)} | not reached: "
          f"{len(output['skills_of_the_act_with_no_skill_pointing_to_them'])}")


if __name__ == "__main__":
    main()
