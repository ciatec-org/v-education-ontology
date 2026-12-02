"""Extraction of the tables of the BNCC final version (EI and EF), for the full chain.

The EI and EF part has the same layout as the text approved in 2017, shifted by
2 pages (SHIFT); the EM is extracted by extract_upper_secondary.py. Rules in tools/br_bncc/METHOD.md.
Usage: python -P tools/br_bncc/extract_tables.py   ->  data/br/bncc-2018-tables.json

Reads the text layer with positions (PyMuPDF) and rebuilds the tables from the
geometry of the page: columns from the x position of the headers, table rows
from the horizontal rules drawn, bands (campo de atuação, eixo) from the text
in capitals before the first table content. Nothing is typed by hand.

The hyphenation log and the warnings are part of the output file: their context
labels and decision texts are stored values and are written in Portuguese.
"""
import json
import re
import sys
from collections import Counter

from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[2]
PDF = str(ROOT / 'sources' / 'br-bncc' / 'BNCC_EI_EF_110518_versaofinal_site.pdf')
SHIFT = 2  # pages more than the 2017 PDF, in the EI and EF part
OFFSET = 2  # printed page = PDF page - 2
# The "(" is optional: in EF09GE01 (PDF 393) the document prints the code without it.
CODE = re.compile(r'\(?(E[IF]\d{2}[A-Z]{2}\d{2})\)')
LIGATURES = {'\ufb01': 'fi', '\ufb02': 'fl'}
SUPERSCRIPT = str.maketrans('0123456789', '\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079')

# Visual check of the printed page (rendered image), when the text layer
# is not enough. Each entry: what the page prints and where it was checked.
HYPHEN_CHECKED = {  # end-of-line hyphen that is the hyphen of the word
    'gr\u00e1fico-espacial': 'PDF 159, EF69LP48',
    'p\u00f3s-escrita': 'PDF 256, unidade tem\u00e1tica de L\u00edngua Inglesa 8\u00ba ano',
}
VISUAL_CORRECTIONS = {  # code: (text layer, printed page, PDF page)
    'EF07MA33': ('o n\u00famero como', 'o n\u00famero \u03c0 como', 311),  # PDF p. 311, checked against the page image on 2026-11-06
}

SUBJECTS = {'LÍNGUA PORTUGUESA': 'LP', 'ARTE': 'AR', 'EDUCAÇÃO FÍSICA': 'EF', 'LÍNGUA INGLESA': 'LI',
            'MATEMÁTICA': 'MA', 'CIÊNCIAS': 'CI', 'GEOGRAFIA': 'GE', 'HISTÓRIA': 'HI',
            'ENSINO RELIGIOSO': 'ER'}

doc = fitz.open(PDF)


def lines(pn):
    """Text lines of PDF page `pn` (1-indexed): dicts with x0,y0,x1,text,font,size."""
    out = []
    for b in doc[pn - 1].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            size = max(s['size'] for s in l['spans'])
            # numeric superscript (cm³, ax²): span much smaller than the rest of the line
            t = ''.join(s['text'].translate(SUPERSCRIPT) if s['size'] < size - 3 and s['text'].strip().isdigit()
                        else s['text'] for s in l['spans'])
            for k, v in LIGATURES.items():
                t = t.replace(k, v)
            t = t.replace('\u2028', ' ')
            t = re.sub(r'[\x00-\x08\x0b-\x1f]', '', t)  # InDesign control characters (e.g. \x07 after '\u2022')
            if not t.strip():
                continue
            sp = l['spans'][0]
            out.append({'x0': l['bbox'][0], 'y0': l['bbox'][1], 'x1': l['bbox'][2], 't': t.rstrip(),
                        'font': sp['font'], 'size': round(sp['size'], 1), 'page': pn})
    return sorted(out, key=lambda r: (round(r['y0'], 0), r['x0']))


def rules(pn):
    """Horizontal rules of the page: (x0, y, x1)."""
    return [(r.x0, r.y0, r.x1) for r in (d['rect'] for d in doc[pn - 1].get_drawings())
            if abs(r.y1 - r.y0) < 1 and r.x1 - r.x0 > 20]


# ------------------------------------------------------------ hyphenation
# Lexicon of the document itself: words with an internal hyphen and whole words
# that appear in the middle of a line (where there is no break), to decide whether
# an end-of-line hyphen is a syllable break or the hyphen of the word.
FULL_TEXT = '\n'.join(p.get_text() for p in doc)
for k, v in LIGATURES.items():
    FULL_TEXT = FULL_TEXT.replace(k, v)
WORDS = Counter(re.findall(r'[\wÀ-ú]+(?:-[\wÀ-ú]+)*', FULL_TEXT))
HYPHENATION = []  # record of each decision


def join(parts, ctx):
    """Joins lines of the same cell. Declared rules:
    - ends in '/' : joins without a space (break after the slash);
    - ends in '-' : decides by the lexicon of the document; ambiguous goes to review;
    - otherwise   : joins with one space."""
    txt = ''
    for p in parts:
        p = p.strip()
        if not txt:
            txt = p
            continue
        if txt.endswith('/'):
            txt += p
        elif txt.endswith('-') and not txt.endswith(' -'):
            before = re.search(r'([\wÀ-ú-]+)-$', txt).group(1)
            after = re.match(r'([\wÀ-ú-]+)', p)
            after = after.group(1) if after else ''
            hyphenated, joined = f'{before}-{after}', f'{before}{after}'
            n_hyphenated, n_joined = WORDS.get(hyphenated, 0), WORDS.get(joined, 0)
            if hyphenated in HYPHEN_CHECKED:
                txt += p; d = f'mantém hífen (conferência visual: {HYPHEN_CHECKED[hyphenated]})'
            elif n_hyphenated and not n_joined:
                txt += p; d = 'mantém hífen'
            elif n_joined and not n_hyphenated:
                txt = txt[:-1] + p; d = 'quebra silábica'
            elif after[:1].isupper():
                txt += p; d = 'mantém hífen (maiúscula)'
            else:
                # no evidence: an ordinary Portuguese word is a syllable break
                txt = txt[:-1] + p
                d = 'quebra silábica (sem evidência; conferir)' if not (n_hyphenated or n_joined) else \
                    f'AMBÍGUO com={n_hyphenated} sem={n_joined}: tratado como quebra (conferir)'
            HYPHENATION.append({'context': ctx, 'hyphenated': hyphenated, 'joined': joined, 'decision': d})
        else:
            txt += ' ' + p
    return re.sub(r' {2,}', ' ', txt).strip()


def paragraphs(ls, gap=15.5):
    """Groups lines of the same column into paragraphs by vertical spacing.
    A space larger than the line spacing opens a new paragraph, except when the previous
    line ends in '/' or '-' or the next one starts in lower case (the sentence continues)."""
    groups, last = [], None
    for l in ls:
        t = l['t'].strip()
        continues = last is not None and (last['t'].rstrip().endswith(('/', '-')) or t[:1].islower())
        # an item with a '•' marker opens a paragraph; so does returning to the margin after an indented item
        marker = t.startswith('•') or (last is not None and l['x0'] < last['x0'] - 5)
        if last is None or marker or (l['y0'] - last['y0'] > gap and not continues):
            groups.append([])
        groups[-1].append(l)
        last = l
    return groups


def correct(code, text):
    if code in VISUAL_CORRECTIONS:
        old, new, _ = VISUAL_CORRECTIONS[code]
        assert old in text, f'{code}: passage to correct not found'
        text = text.replace(old, new, 1)
    return text


# ------------------------------------------------------------ Ensino Fundamental
def ef_tables():
    """Pairs (left, right) of the EF tables, with the table title."""
    pairs = []
    for pn in range(56 + SHIFT, 461):  # EF ends before the EM (PDF 461+)
        ls = lines(pn)
        tit = [l for l in ls if l['size'] >= 16 and l['y0'] < 200]
        head = [l for l in ls if l['t'].strip().startswith('OBJETOS DE CONHECIMENTO') and 'Medium' in l['font']]
        if tit and head:
            pairs.append((pn, ' '.join(t['t'].strip() for t in tit), head[0]['x0']))
    return pairs


def extract_ef():
    objectives, warnings = [], []
    state = {}  # carries band and column 1 across pages of the same table
    for pl, title, x_ko in ef_tables():
        pr = pl + 1
        base = title.replace('(Continuação)', '').strip()
        subject_name, table_years = [s.strip() for s in base.split('–', 1)]
        subject = SUBJECTS[subject_name]
        if base != state.get('table'):
            state = {'table': base, 'band': None, 'band_text': None, 'col1': None, 'col1_note': None}
        L = [l for l in lines(pl) if 110 < l['y0'] < 790]
        R = [l for l in lines(pr) if 110 < l['y0'] < 790]
        head_y = next(l['y0'] for l in L if l['t'].strip().startswith('OBJETOS DE CONHECIMENTO'))
        L = [l for l in L if l['y0'] > head_y + 5]
        R = [l for l in R if l['y0'] > head_y + 5 and not re.fullmatch(r'\d+º ANO', l['t'].strip())]
        # bands: text in capitals in column 1, regular font (campo de atuação / eixo)
        band_start = [l for l in L if l['x0'] < 80 and 'Book' in l['font'] and
                      re.match(r'(CAMPO|EIXO|TODOS OS CAMPOS|DIMENSÃO)', l['t'].strip())]
        content = [l for l in L if (l['x0'] < 80 and 'Book' not in l['font']) or l['x0'] >= x_ko - 2] + \
                  [l for l in R if CODE.match(l['t'].strip())]
        bands = []
        for f in band_start:
            end = min([c['y0'] for c in content if c['y0'] > f['y0'] + 1] + [790])
            bands.append((f['y0'], end))
        def in_band(l):
            return any(a - 1 <= l['y0'] < b - 1 for a, b in bands)
        previous_band = state['band']  # comes from the previous page of the same table
        page_bands = []  # (y, name) of the bands of this page
        for a, b in bands:
            tl = [l for l in L if a - 1 <= l['y0'] < b - 1]
            tr = [l for l in R if a - 1 <= l['y0'] < b - 1]
            txt = join([l['t'] for l in tl] + [l['t'] for l in tr], f'faixa p{pl}')
            name = re.split(r' – ', txt, maxsplit=1)[0] if ' – ' in txt else txt
            page_bands.append((a, name))
            BANDS.setdefault((base, name), {'text': txt, 'pdf_page': pl})
            state['band'] = name
        def band_of(y):
            above = [n for a, n in page_bands if a < y]
            return above[-1] if above else previous_band
        L = [l for l in L if not in_band(l)]
        R = [l for l in R if not in_band(l)]
        # table row separators: only the rules of the knowledge-object column (left page)
        # and the bands. Rules of the right page that do not exist on the left only subdivide
        # the skills column inside the same knowledge-object cell.
        seps = sorted({round(y) for x0, y, x1 in rules(pl) if x0 >= x_ko - 15 and x1 > 540} |
                      {round(b) for a, b in bands} | {round(a) for a, b in bands})
        row_of = lambda y: sum(1 for s in seps if s <= y + 2)
        # column 1 (unidade temática / prática): its own rules define the cells
        seps1 = sorted({round(y) for x0, y, x1 in rules(pl) if x0 < 70 and x1 < x_ko}
                       | {round(a) for a, b in bands} | {round(b) for a, b in bands})
        col1 = [l for l in L if l['x0'] < x_ko - 15]
        cells1 = {}
        for l in col1:
            k = sum(1 for s in seps1 if s <= l['y0'] + 2)
            cells1.setdefault(k, []).append(l)
        col1_per_cell = {}
        for k, ls in cells1.items():
            # the footnote of the cell starts at '*' and runs to the end of the cell
            start = next((i for i, l in enumerate(ls) if l['t'].lstrip().startswith('*')), len(ls))
            name, note = ls[:start], ls[start:]
            col1_per_cell[k] = (join([l['t'] for l in name], f'col1 p{pl}') if name else None,
                                join([l['t'] for l in note], f'nota p{pl}') if note else None,
                                min(l['y0'] for l in ls))
        def col1_of(y):
            k = sum(1 for s in seps1 if s <= y + 2)
            if k in col1_per_cell and col1_per_cell[k][0]:
                return col1_per_cell[k]
            return None
        # knowledge objects per table row
        ko = {}
        for g in paragraphs([l for l in L if l['x0'] >= x_ko - 2]):
            ko.setdefault(row_of(g[0]['y0']), []).append(join([l['t'] for l in g], f'oc p{pl}'))
        # skills: start at the code; continuation by the same x column
        opened = []
        for l in R:
            m = CODE.match(l['t'].strip())
            if m:
                opened.append({'code': m.group(1), 'x0': l['x0'], 'y0': l['y0'], 'parts': [l['t'].strip()[m.end():].strip()]})
            else:
                cand = [h for h in opened if abs(h['x0'] - l['x0']) < 4 and h['y0'] < l['y0']]
                if not cand:
                    warnings.append(f'p{pr}: linha sem habilidade: {l["t"][:60]}')
                    continue
                max(cand, key=lambda h: h['y0'])['parts'].append(l['t'])
        for h in opened:
            row = row_of(h['y0'])
            c1 = col1_of(h['y0'])
            if c1:
                state['col1'], state['col1_note'] = c1[0], c1[1]
            objectives.append({
                'code': h['code'], 'subject': subject, 'table': base, 'table_years': table_years,
                'band': band_of(h['y0']), 'col1': state['col1'], 'col1_note': state['col1_note'],
                'knowledge_objects': ko.get(row, []), 'text': correct(h['code'], join(h['parts'], h['code'])),
                'pdf_page': pr, 'page': pr - OFFSET, 'table_row': row,
            })
    return objectives, warnings


BANDS = {}  # (table, band name) -> full text of the band


# ------------------------------------------------------------ Educação Infantil
EI_FIELDS = {'EO': 'O eu, o outro e o nós', 'CG': 'Corpo, gestos e movimentos',
             'TS': 'Traços, sons, cores e formas', 'EF': 'Escuta, fala, pensamento e imaginação',
             'ET': 'Espaços, tempos, quantidades, relações e transformações'}


def extract_ei():
    """'CAMPO DE EXPERIÊNCIAS' tables (PDF 45 to 52): three columns per age group.
    The table row (same height in the three columns) is recorded as it is on the page."""
    objs, age_groups, global_row = [], {}, {}
    for pn in range(44 + SHIFT, 54 + SHIFT):
        ls = [l for l in lines(pn) if 140 < l['y0'] < 790]
        codes = [l for l in ls if CODE.match(l['t'].strip())]
        if not codes:
            continue
        # headers of the age groups (only on the first page of each field)
        for l in ls:
            if l['size'] < 10 and 'Book' in l['font'] and l['y0'] < 215:
                age_groups.setdefault((pn, round(l['x0'])), []).append(l['t'])
        columns = sorted({round(c['x0']) for c in codes})
        opened = []
        for l in ls:
            if l['size'] < 10 or l['t'].strip().startswith('OBJETIVOS DE APRENDIZAGEM'):
                continue
            m = CODE.match(l['t'].strip())
            if m:
                opened.append({'code': m.group(1), 'x0': l['x0'], 'y0': l['y0'],
                               'parts': [l['t'].strip()[m.end():].strip()]})
            else:
                cand = [h for h in opened if abs(h['x0'] - l['x0']) < 4 and h['y0'] < l['y0']]
                max(cand, key=lambda h: h['y0'])['parts'].append(l['t'])
        heights = sorted({round(h['y0']) for h in opened})
        for h in opened:
            field = h['code'][4:6]
            k = (field, pn)
            objs.append({'code': h['code'], 'field': field, 'group': h['code'][2:4],
                         'text': correct(h['code'], join(h['parts'], h['code'])),
                         'pdf_page': pn, 'page': pn - OFFSET,
                         'page_row': heights.index(round(h['y0'])) + 1, 'y': round(h['y0'])})
    # table row: position of the row counted along the pages of the same field
    for field in EI_FIELDS:
        seq = sorted({(o['pdf_page'], o['y']) for o in objs if o['field'] == field})
        for o in objs:
            if o['field'] == field:
                o['table_row'] = seq.index((o['pdf_page'], o['y'])) + 1
    for o in objs:
        del o['y']
    # labels of the age groups: those of the first page of the table (PDF 45), left to right
    p0 = min(pn for pn, x in age_groups)
    labels = [join(parts, 'grupo etário') for (pn, x), parts in sorted(age_groups.items()) if pn == p0]
    return objs, labels


# ------------------------------------------------------------ official lists
def numbered_list(pn, title_start, expected):
    """Items '1.' to 'n.' under a title, on page `pn` and, if needed, on the next one."""
    items, title = [], None
    for p in (pn, pn + 1):
        ls = lines(p)
        if p == pn:
            i0 = next(i for i, l in enumerate(ls) if l['t'].strip().startswith(title_start))
            tit = [ls[i0]]
            for l in ls[i0 + 1:]:
                if l['size'] == ls[i0]['size'] and abs(l['x0'] - ls[i0]['x0']) < 2:
                    tit.append(l)
                else:
                    break
            title = join([l['t'] for l in tit], 'título')
            ls = [l for l in ls if l['y0'] > tit[-1]['y0']]
        nums = [l for l in ls if re.match(r'\d+\.\s', l['t'].strip()) and 'Light' not in l['font']]
        if not nums:
            continue
        x_num = nums[0]['x0']
        cont = [l for l in ls if 'Light' in l['font'] and x_num + 10 < l['x0'] < x_num + 25]
        # a justified line with wide gaps comes as several pieces: the others follow the first on its line
        cont += [l for l in ls if 'Light' in l['font'] and l['x0'] >= x_num + 25
                 and any(abs(l['y0'] - c['y0']) < 2 for c in cont)]
        for l in sorted([l for l in nums if abs(l['x0'] - x_num) < 4] + cont, key=lambda l: (round(l['y0']), l['x0'])):
            m = re.match(r'(\d+)\.\s+', l['t'].strip())
            if m and abs(l['x0'] - x_num) < 4:
                if int(m.group(1)) != len(items) + 1:
                    break
                items.append({'number': int(m.group(1)), 'parts': [l['t'].strip()[m.end():]], 'pdf_page': p})
            elif items:
                items[-1]['parts'].append(l['t'])
        if len(items) >= expected:
            break
    out = [{'number': i['number'], 'text': join(i['parts'], f'{title_start} {i["number"]}'),
            'pdf_page': i['pdf_page'], 'page': i['pdf_page'] - OFFSET} for i in items]
    assert len(out) == expected, f'{title}: {len(out)} items, expected {expected}'
    return title, out


LISTS = [  # (key, PDF page of the title, start of the title, expected items)
    ('competencias-gerais', 11, 'COMPETÊNCIAS GERAIS DA EDUCAÇÃO BÁSICA', 10),
    ('linguagens', 67, 'COMPETÊNCIAS ESPECÍFICAS DE LINGUAGENS', 6),
    ('lingua-portuguesa', 89, 'COMPETÊNCIAS ESPECÍFICAS DE LÍNGUA PORTUGUESA', 10),
    ('arte', 200, 'COMPETÊNCIAS ESPECÍFICAS DE ARTE', 9),
    ('educacao-fisica', 225, 'COMPETÊNCIAS ESPECÍFICAS DE EDUCAÇÃO FÍSICA', 10),
    ('lingua-inglesa', 248, 'COMPETÊNCIAS ESPECÍFICAS DE LÍNGUA INGLESA', 6),
    ('matematica-area', 269, 'COMPETÊNCIAS ESPECÍFICAS DE MATEMÁTICA', 8),
    ('ciencias-da-natureza', 326, 'COMPETÊNCIAS ESPECÍFICAS DE CIÊNCIAS DA NATUREZA', 8),
    ('ciencias-humanas', 359, 'COMPETÊNCIAS ESPECÍFICAS DE CIÊNCIAS HUMANAS', 7),
    ('geografia', 368, 'COMPETÊNCIAS ESPECÍFICAS DE GEOGRAFIA', 7),
    ('historia', 404, 'COMPETÊNCIAS ESPECÍFICAS DE HISTÓRIA', 7),
    ('ensino-religioso', 439, 'COMPETÊNCIAS ESPECÍFICAS DE ENSINO RELIGIOSO', 6),
]


def ei_rights():
    """Six learning rights (PDF 38): items with a '•' marker."""
    ls = [l for l in lines(38 + SHIFT) if l['y0'] > 150 and l['y0'] < 600]
    items = []
    for l in ls:
        t = l['t'].strip()
        if t.startswith('•'):
            items.append([t.lstrip('•').strip()])
        elif items and l['x0'] > 115:
            items[-1].append(t)
    out = []
    for i, parts in enumerate(items, 1):
        txt = join(parts, f'direito {i}')
        out.append({'number': i, 'right': re.match(r'[\wÀ-ú-]+', txt).group(0), 'text': txt,
                    'pdf_page': 38 + SHIFT, 'page': 36 + SHIFT - OFFSET + 2})
    assert len(out) == 6
    return out


def ei_synthesis():
    """'SÍNTESE DAS APRENDIZAGENS' table (PDF 54 and 55): field × learning."""
    out = []
    field = None
    for pn in (54 + SHIFT, 55 + SHIFT):
        ls = [l for l in lines(pn) if 125 < l['y0'] < 790]
        col1 = [l for l in ls if l['x0'] < 190]
        col2 = [l for l in ls if l['x0'] >= 190]
        labels = []
        for g in paragraphs(col1):
            labels.append((g[0]['y0'], join([l['t'] for l in g], 'síntese campo')))
        for g in paragraphs(col2, gap=15):
            y = g[0]['y0']
            above = [r for r in labels if r[0] <= y + 2]
            if above:
                field = above[-1][1]
            out.append({'field': field, 'text': join([l['t'] for l in g], 'síntese'),
                        'pdf_page': pn, 'page': pn - OFFSET})
    return out


if __name__ == '__main__':
    objectives, warnings = extract_ef()
    bands = [{'table': q, 'name': n, **v} for (q, n), v in BANDS.items()]
    ei, group_labels = extract_ei()
    lists = {}
    for key, pn, start, n in LISTS:
        title, items = numbered_list(pn, start, n)
        lists[key] = {'title': title, 'items': items}
    output = {'document': {'file': 'sources/br-bncc/BNCC_EI_EF_110518_versaofinal_site.pdf', 'pages': doc.page_count},
              'objectives_ef': objectives, 'bands_ef': bands, 'objectives_ei': ei, 'age_groups_ei': group_labels,
              'rights_ei': ei_rights(), 'synthesis_ei': ei_synthesis(), 'lists': lists,
              'hyphenation': HYPHENATION, 'warnings': warnings}
    (ROOT / 'data' / 'br').mkdir(parents=True, exist_ok=True)
    json_text = json.dumps(output, ensure_ascii=False, indent=1) + chr(10)
    (ROOT / 'data' / 'br' / 'bncc-2018-tables.json').write_text(json_text, encoding='utf-8', newline=chr(10))
    print(len(objectives), 'EF skills;', len(ei), 'EI objectives;', len(warnings), 'warnings;',
          Counter(h['subject'] for h in objectives))
    print('lists:', {k: len(v['items']) for k, v in lists.items()})
    print('synthesis:', len(output['synthesis_ei']), 'groups:', group_labels)
    for a in warnings[:20]:
        print(' ', a)
