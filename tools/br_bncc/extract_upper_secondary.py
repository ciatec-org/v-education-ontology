"""Extraction of the Ensino Médio of the BNCC final version: skills with the full chain.

Usage:
    python -P tools/br_bncc/extract_upper_secondary.py   ->  data/br/bncc-2018-upper-secondary.json

The EM has no thematic unit and no knowledge object like the EF. The chain is:
- area -> specific competence of the area -> skill (LGG, MAT, CNT, CHS); the
  competence is the 1st digit after the abbreviation (EM13LGG101 -> competence 1), checked
  against the section of the page where the skill appears;
- Língua Portuguesa: campo de atuação social -> práticas -> skill, with the
  specific competences of Linguagens given in the column to the right of the table;
- Matemática: besides the competence, the thematic units of the EM (Números e álgebra,
  Geometria e medidas, Probabilidade e estatística) list the skills again
  (N:N relation, reference only; the text comes from the section of the competence).

Reuses the line reading, the hyphenation and the numbered lists of extract_tables.py.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import extract_tables as Q  # noqa: E402

ROOT = Q.ROOT
CODE = re.compile(r'\((EM13(?:LP\d{2}|[A-Z]{3}\d{3}))\)\s*')
PAGES = range(461, Q.doc.page_count + 1)
AREAS = {'LGG': 'Linguagens e suas Tecnologias', 'MAT': 'Matemática e suas Tecnologias',
         'CNT': 'Ciências da Natureza e suas Tecnologias', 'CHS': 'Ciências Humanas e Sociais Aplicadas'}
EM_LISTS = [  # (area, PDF page of the title, start of the title, expected items)
    ('LGG', 492, 'COMPETÊNCIAS ESPECÍFICAS DE LINGUAGENS E SUAS', 7),
    ('MAT', 533, 'COMPETÊNCIAS ESPECÍFICAS DE MATEMÁTICA E SUAS', 5),
    ('CNT', 555, 'COMPETÊNCIAS ESPECÍFICAS DE CIÊNCIAS DA NATUREZA E', 3),
    ('CHS', 572, 'COMPETÊNCIAS ESPECÍFICAS DE CIÊNCIAS HUMANAS E', 6),
]
MAT_UNITS = ['NÚMEROS E ÁLGEBRA', 'GEOMETRIA E MEDIDAS', 'PROBABILIDADE E ESTATÍSTICA']
RE_FIELD = re.compile(r'^(CAMPO .+|TODOS OS CAMPOS DE ATUAÇÃO SOCIAL)$')
RE_COMPS = re.compile(r'^\d+(?:\s*,\s*\d+)*(?:\s*e\s*\d+)?$')


def header(l):
    return any(k in l['font'] for k in ('Bold', 'Medium')) and not CODE.match(l['t'].strip())


def main():
    objectives = {}  # code -> record (1st occurrence in the section of the competence or of the field)
    mat_units = []   # (unit, code)
    field = practice = unit = None
    for pn in PAGES:
        ls = [l for l in Q.lines(pn) if 60 < l['y0'] < 790]
        i = 0
        while i < len(ls):
            l = ls[i]
            t = l['t'].strip()
            if header(l) and RE_FIELD.match(t):
                field, practice = t, None
            elif header(l) and t == 'PRÁTICAS':
                parts = []
                j = i + 1
                while j < len(ls) and header(ls[j]) and not ls[j]['t'].strip().startswith(('Competências', 'Habilidades')):
                    parts.append(ls[j]['t'])
                    j += 1
                practice = Q.join(parts, f'práticas p{pn}')
            elif header(l) and t in MAT_UNITS:
                unit = t
            m = CODE.match(t)
            if m and l['x0'] < 400:
                code = m.group(1)
                parts, last, comps = [t[m.end():]], l, []
                j = i + 1
                while j < len(ls):
                    n = ls[j]
                    nt = n['t'].strip()
                    if n['x0'] > 400 and RE_COMPS.match(nt) and abs(n['y0'] - l['y0']) < 4:
                        comps = [int(x) for x in re.findall(r'\d+', nt)]
                    elif (abs(n['x0'] - l['x0']) < 4 and n['y0'] - last['y0'] < 18 and not CODE.match(nt)
                          and not header(n)):
                        parts.append(n['t'])
                        last = n
                    elif n['y0'] > last['y0'] + 1 and n['x0'] < 400:
                        break
                    j += 1
                text = Q.correct(code, Q.join(parts, code))
                if pn >= 545 and pn <= 548:
                    mat_units.append({'unit': unit, 'code': code, 'text': text, 'pdf_page': pn})
                elif code not in objectives:
                    abbrev = re.match(r'EM13([A-Z]+)', code).group(1)
                    rec = {'code': code, 'text': text, 'pdf_page': pn, 'page': pn - Q.OFFSET}
                    if abbrev == 'LP':
                        rec.update(area='LGG', subject='LP', activity_field=field, practices=practice,
                                   competences=comps)
                    else:
                        rec.update(area=abbrev, competences=[int(code[7])])
                    objectives[code] = rec
                i = j
                continue
            i += 1

    competences = {}
    for area, pn, start, n in EM_LISTS:
        title, items = Q.numbered_list(pn, start, n)
        competences[area] = {'title': title, 'area': AREAS[area], 'items': items}

    output = {'document': {'file': 'sources/br-bncc/BNCC_EI_EF_110518_versaofinal_site.pdf'},
              'objectives_em': [objectives[k] for k in sorted(objectives)],
              'thematic_units_mat': mat_units,
              'specific_competences_em': competences}
    (ROOT / 'data' / 'br' / 'bncc-2018-upper-secondary.json').write_text(
        json.dumps(output, ensure_ascii=False, indent=1) + chr(10), encoding='utf-8', newline=chr(10))
    per_area = {}
    for h in objectives.values():
        per_area[h.get('subject', h['area'])] = per_area.get(h.get('subject', h['area']), 0) + 1
    print(len(objectives), 'EM skills', per_area, '| MAT units:', len(mat_units),
          '| competences:', {a: len(c['items']) for a, c in competences.items()})


if __name__ == '__main__':
    main()
