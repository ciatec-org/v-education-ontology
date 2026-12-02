"""Extraction of the tables of the BNCC Computação: *Computação na Educação Básica:
Complemento à BNCC*, annex to Parecer CNE/CEB 2/2022 (75 PDF pages).

Reads the text layer with positions (PyMuPDF) and rebuilds the tables from the
page geometry: columns from the vertical rules (or, where one is missing, from
the midpoint between the headers), table rows from the horizontal rules, and the
double page (skill on the left, explanation and examples on the right) from the
height of each row. Nothing is typed by hand; the exceptions are in the maps
below, each with the page checked on the image. Rules in tools/br_bncc/METHOD.md.

Usage: python -P tools/br_bncc/extract_computing.py  ->  data/br/bncc-computacao-2022-tables.json
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[2]
PDF = str(ROOT / 'sources' / 'br-bncc' / 'anexo-ao-parecer-cne-ceb-no-2-2022.pdf')
OUTPUT = ROOT / 'data' / 'br' / 'bncc-computacao-2022-tables.json'
OFFSET = 4  # printed page = PDF page - 4
CODE = re.compile(r'^\((E[IFM]\d{2}CO\d{2,3})\)\s*')
LIGATURES = {'ﬁ': 'fi', 'ﬂ': 'fl'}

# Visual check of the printed page (rendered image), when the text layer is not
# enough. Each entry: what the page prints and where it was checked.
PRINTED_CODE = {  # code as printed -> recognised code
    'EF05CO011': ('EF05CO11', 'PDF 36: printed with three digits; the 5th-year sequence runs from EF05CO01 to EF05CO11'),
}
# The notes of the three maps below are copied into the output, in the language of the document.
CHECKED_HYPHEN = {  # end-of-line hyphen that is a hyphen of the word
    'vice-versa': 'PDF 33, EF05CO03 (grafia com hífen obrigatória)',
    'inglês-espanhol': 'PDF 63, EF69CO10 (mesma linha impressa traz "português-inglês")',
    'on-line': 'PDF 45, EF06CO09 (ambíguo: o documento usa "online" e "on-line"; mantém o hífen impresso)',
}

BREAK_WITHOUT_HYPHEN = {  # word split at the end of the line without a hyphen (narrow column)
    'responsabilidad e': ('responsabilidade', 'PDF 58, objeto de conhecimento de EF09CO06 a EF09CO09'),
}

AXES = {'PENSAMENTO COMPUTACIONAL': 'Pensamento Computacional', 'MUNDO DIGITAL': 'Mundo Digital',
        'CULTURA DIGITAL': 'Cultura Digital'}

LABELS = {'EIXO', 'OBJETO DE CONHECIMENTO', 'HABILIDADE', 'OBJETIVO DE APRENDIZAGEM', 'COMPETÊNCIA ESPECÍFICA',
          'EXPLICAÇÃO DA HABILIDADE', 'EXEMPLOS'}

# Name of each inherited field as written in the review notes of the output.
FIELD_IN_NOTE = {'printed_axis': 'eixo_impresso', 'knowledge_object': 'objeto', 'sub_object': 'subobjeto',
                 'general_statement': 'enunciado_geral', 'competence_text': 'competencia_texto'}

doc = fitz.open(PDF)


def clean(t):
    for k, v in LIGATURES.items():
        t = t.replace(k, v)
    t = t.replace('\u2028', ' ').replace('\xa0', ' ')
    return re.sub(r'[\x00-\x08\x0b-\x1f]', '', t)


def words(pn):
    """Horizontal words of PDF page `pn` (1-indexed)."""
    out = []
    for x0, y0, x1, y1, t, *_ in doc[pn - 1].get_text('words'):
        t = clean(t)
        if t.strip() and (x1 - x0) >= (y1 - y0) * 0.2:
            out.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 't': t})
    return out


def dict_lines(pn):
    """Lines of the text dictionary, with the direction (for the rotated text of the axis)."""
    out = []
    for b in doc[pn - 1].get_text('dict')['blocks']:
        for l in b.get('lines', []):
            t = clean(''.join(s['text'] for s in l['spans'])).strip()
            if t:
                x0, y0, x1, y1 = l['bbox']
                out.append({'x0': x0, 'y0': y0, 'x1': x1, 'y1': y1, 't': t, 'dir': l['dir'],
                            'size': round(max(s['size'] for s in l['spans']), 1)})
    return out


def group_lines(ws):
    """Groups words into lines by height; each line: x0, x1, y0, text, width of the 1st word."""
    ws = sorted(ws, key=lambda w: (w['y0'], w['x0']))
    groups = []
    for w in ws:
        if groups and abs((w['y0'] + w['y1']) / 2 - groups[-1]['ym']) < 3:
            groups[-1]['ws'].append(w)
        else:
            groups.append({'ym': (w['y0'] + w['y1']) / 2, 'ws': [w]})
    out = []
    for g in groups:
        g['ws'].sort(key=lambda w: w['x0'])
        out.append({'x0': g['ws'][0]['x0'], 'x1': g['ws'][-1]['x1'], 'y0': min(w['y0'] for w in g['ws']),
                    't': ' '.join(w['t'] for w in g['ws']), 'w0': g['ws'][0]['x1'] - g['ws'][0]['x0']})
    return out


def inside(ws, x0, x1, y0, y1):
    return [w for w in ws if x0 <= (w['x0'] + w['x1']) / 2 < x1 and y0 <= (w['y0'] + w['y1']) / 2 < y1]


# ------------------------------------------------------------ hyphenation
FULL_TEXT = clean('\n'.join(p.get_text() for p in doc))
LEXICON = Counter(re.findall(r'[\wÀ-ú]+(?:-[\wÀ-ú]+)*', FULL_TEXT))
HYPHENATION = []  # record of each decision


def join(txt, p, ctx):
    """Joins line `p` to the text `txt` at a line break that is not a paragraph:
    - ends in '/' : joins without a space;
    - ends in '-' inside a web address: joins without a space and keeps the hyphen;
    - ends in '-' : decides by the lexicon of the document; ambiguous goes to review;
    - otherwise   : joins with one space.
    The decision recorded in the output is written in the language of the document."""
    p = p.strip()
    if not txt:
        return p
    last = txt.split()[-1] if txt.split() else ''
    if txt.endswith('/'):
        return txt + p
    if txt.endswith('-') and not txt.endswith(' -'):
        if '://' in last or 'www.' in last:
            HYPHENATION.append({'ctx': ctx, 'hyphenated': last + p.split()[0], 'decision': 'mantém hífen (endereço web)'})
            return txt + p
        before = re.search(r'([\wÀ-ú-]+)-$', txt)
        before = before.group(1) if before else ''
        after = re.match(r'([\wÀ-ú-]+)', p)
        after = after.group(1) if after else ''
        hyphenated, joined = f'{before}-{after}', f'{before}{after}'
        n_hyphenated, n_joined = LEXICON.get(hyphenated, 0), LEXICON.get(joined, 0)
        if hyphenated in CHECKED_HYPHEN:
            r, d = txt + p, f'mantém hífen (conferência visual: {CHECKED_HYPHEN[hyphenated]})'
        elif n_hyphenated and not n_joined:
            r, d = txt + p, 'mantém hífen'
        elif n_joined and not n_hyphenated:
            r, d = txt[:-1] + p, 'quebra silábica'
        elif after[:1].isupper():
            r, d = txt + p, 'mantém hífen (maiúscula)'
        else:
            r = txt[:-1] + p
            d = 'quebra silábica (sem evidência; conferir)' if not (n_hyphenated or n_joined) else \
                f'AMBÍGUO com={n_hyphenated} sem={n_joined}: tratado como quebra (conferir)'
        HYPHENATION.append({'ctx': ctx, 'hyphenated': hyphenated, 'joined': joined, 'decision': d})
        return r
    if ('://' in last or last.startswith('www.')) and not re.search(r'[)\].,;:]$', last) \
            and re.match(r'[\w/#?=&.%-]', p) and not p[:1].isupper():
        # address split without hyphen or slash: the continuation has no space
        HYPHENATION.append({'ctx': ctx, 'hyphenated': last + p.split()[0], 'decision': 'endereço web continuado'})
        return txt + p
    return txt + ' ' + p


def running_text(ls, ctx):
    """Single-paragraph cell (skill, knowledge object, competence): all lines joined."""
    txt = ''
    for l in ls:
        txt = join(txt, l['t'], ctx)
    for k, (v, where) in BREAK_WITHOUT_HYPHEN.items():
        if k in txt:
            txt = txt.replace(k, v)
            HYPHENATION.append({'ctx': ctx, 'hyphenated': v, 'decision': f'palavra partida sem hífen (conferência visual: {where})'})
    return re.sub(r' {2,}', ' ', txt).strip()


MARKER = re.compile(r'(\d+\)|\((?:[ivx]+|[a-e])\)|•|- |Passo \(\d+\))')  # start of a list item


def structured_text(ls, ctx):
    """Cell with paragraphs and lists (explanation, examples). Declared rules:
    - vertical gap larger than 1.5 line spacing: new paragraph (blank line);
    - the 1st word of the next line would fit in the previous line, or the line
      starts with a list marker: real line break;
    - otherwise: the sentence continues (joins as in `join`)."""
    if not ls:
        return ''
    gaps = [b['y0'] - a['y0'] for a, b in zip(ls, ls[1:]) if b['y0'] - a['y0'] > 5]
    spacing = min(gaps) if gaps else 11.5
    width = max(l['x1'] - l['x0'] for l in ls)
    left = min(l['x0'] for l in ls)
    txt = ls[0]['t']
    for a, b in zip(ls, ls[1:]):
        if b['y0'] - a['y0'] > spacing * 1.5:
            txt += '\n\n' + b['t']
        elif a['t'].endswith('-') and not a['t'].endswith(' -'):
            txt = join(txt, b['t'], ctx)
        elif (a['x1'] - left) + 2.6 + b['w0'] < width - 1 or MARKER.match(b['t']):
            txt += '\n' + b['t']
        else:
            txt = join(txt, b['t'], ctx)
    return re.sub(r' {2,}', ' ', txt).strip()


# ------------------------------------------------------------ table geometry
def geometry(pn):
    """Top and bottom of the table, vertical and horizontal rules of the page."""
    p = doc[pn - 1]
    vs, hs, fills = [], [], []
    for g in p.get_drawings():
        if g['type'] == 'f':
            fills.append(g['rect'])
        for it in g['items']:
            if it[0] != 'l':
                continue
            a, b = it[1], it[2]
            if abs(a.x - b.x) < 1 and abs(b.y - a.y) > 30:
                vs.append(round(a.x, 1))
            elif abs(a.y - b.y) < 1 and abs(b.x - a.x) > 20:
                hs.append((min(a.x, b.x), a.y, max(a.x, b.x)))
    # header band: the filled rectangle that contains the column labels
    lab = [l for l in dict_lines(pn) if l['t'] in LABELS]
    ym = (lab[0]['y0'] + lab[0]['y1']) / 2
    head = [r for r in fills if r.y0 <= ym <= r.y1 and r.height < 32]
    head = min(head, key=lambda r: r.height)
    bottom = max(r.y1 for r in fills if r.y0 >= head.y1 - 1)
    return head.y1, bottom, sorted(set(vs)), hs


def columns(pn, x_left, x_right, headers):
    """Column limits: vertical rules; where a rule is missing between two headers, the midpoint between them."""
    _, _, vs, _ = geometry(pn)
    lim = sorted({x_left, x_right} | {x for x in vs if x_left + 5 < x < x_right - 5})
    ls = dict_lines(pn)
    head = sorted([l for l in ls if l['t'] in headers], key=lambda l: l['x0'])
    for a, b in zip(head, head[1:]):
        if not any(a['x1'] < x < b['x0'] for x in lim):
            lim = sorted(lim + [(a['x1'] + b['x0']) / 2])
    return list(zip(lim, lim[1:]))


def cells(pn, col, top, bottom):
    """Vertical limits of the cells of a column: horizontal rules that cross it."""
    _, _, _, hs = geometry(pn)
    ys = sorted({round(y, 1) for x0, y, x1 in hs if x0 <= col[0] + 2 and x1 >= col[1] - 2 and top + 2 < y < bottom - 2})
    ys = [top] + ys + [bottom]
    return list(zip(ys, ys[1:]))


def cell_of(cls, y):
    for a, b in cls:
        if a <= y < b:
            return a, b
    raise ValueError(f'y={y} outside the table')


def title(pn):
    ts = [l for l in dict_lines(pn) if l['size'] >= 14 and l['t'].startswith('COMPUTAÇÃO')]
    return ts[0]['t'] if ts else None


def axis_of_cell(pn, x0, x1, y0, y1):
    ls = [l for l in dict_lines(pn) if x0 <= (l['x0'] + l['x1']) / 2 < x1 and y0 <= (l['y0'] + l['y1']) / 2 < y1]
    ls.sort(key=lambda l: (l['x0'], l['y0']) if l['dir'][1] else (l['y0'], l['x0']))
    t = re.sub(r'\s+', ' ', ' '.join(l['t'] for l in ls)).strip()
    return t


# ------------------------------------------------------------ tables
REVIEW = []  # left × right alignment and other checks (notes in the language of the document)


def tables():
    pairs = []
    for pn in range(1, doc.page_count):
        t = doc[pn - 1].get_text()
        if re.search(r'\(E[IFM]\d{2}CO\d+\)', t):
            pairs.append((pn, pn + 1))
    return pairs


def extract():
    recs = []
    prev = {}
    for pl, pr in tables():
        tit = title(pl)
        table = re.sub(r'\s*\(CONTINUAÇÃO\)$', '', tit)
        stage = 'EI' if 'EDUCAÇÃO INFANTIL' in table else 'EM' if 'ENSINO MÉDIO' in table else 'EF'
        top, bottom, _, _ = geometry(pl)
        head_l = {'EI': ['EIXO', 'OBJETIVO DE APRENDIZAGEM'], 'EM': ['COMPETÊNCIA ESPECÍFICA', 'HABILIDADE'],
                  'EF': ['EIXO', 'OBJETO DE CONHECIMENTO', 'HABILIDADE']}[stage]
        cols_l = columns(pl, 57, 567, head_l)
        top_r, bottom_r, _, _ = geometry(pr)
        cols_r = columns(pr, 28, 539, ['EXPLICAÇÃO DA HABILIDADE', 'EXEMPLOS'])
        ws_l, ws_r = words(pl), words(pr)
        col_s = cols_l[-1]
        cells_s = cells(pl, col_s, top, bottom)
        cells_r = cells(pr, cols_r[0], top_r, bottom_r)
        for a, b in cells_s:
            ls = group_lines(inside(ws_l, *col_s, a, b))
            if not ls:
                continue
            txt = running_text(ls, f'PDF {pl}')
            m = CODE.match(txt)
            if not m:
                raise ValueError(f'PDF {pl}: cell without an opening code: {txt[:60]}')
            code_pr = m.group(1)
            code = PRINTED_CODE.get(code_pr, (code_pr,))[0]
            if len(CODE.findall(txt)) > 1 or len(re.findall(r'\(E[IFM]\d{2}CO\d+\)', txt)) > 1:
                raise ValueError(f'PDF {pl}: more than one code in the cell')
            r = {'code': code, 'stage': stage, 'table': table, 'text': txt[m.end():].strip(),
                 'page': pl - OFFSET, 'pdf_page': pl, 'pdf_page_right': pr}
            if code_pr != code:
                r['printed_code'] = code_pr
            # left columns: the cell of each one that contains the row of the skill
            ym = (a + b) / 2
            others = []
            for col in cols_l[:-1]:
                ca, cb = cell_of(cells(pl, col, top, bottom), ym)
                if col == cols_l[0] and stage != 'EM':
                    others.append(axis_of_cell(pl, *col, ca, cb))
                else:
                    others.append(running_text(group_lines(inside(ws_l, *col, ca, cb)), f'PDF {pl}'))
            if stage == 'EI':
                r['printed_axis'] = others[0]
            elif stage == 'EM':
                r['competence_text'] = others[0]
            elif len(others) == 2:
                r['printed_axis'], r['knowledge_object'] = others
            elif len(others) == 4:
                r['printed_axis'], r['knowledge_object'], r['sub_object'], r['general_statement'] = others
            else:
                raise ValueError(f'PDF {pl}: {len(cols_l)} unexpected columns')
            # empty cell (page continuation): inherits the previous one of the same table, recorded
            for k in ('printed_axis', 'knowledge_object', 'sub_object', 'general_statement', 'competence_text'):
                if k in r and not r[k]:
                    if prev.get('table') == table and prev.get(k):
                        r[k] = prev[k]
                        REVIEW.append(f'{code}: {FIELD_IN_NOTE[k]} vazio na PDF {pl}, herdado da linha anterior')
                    else:
                        raise ValueError(f'{code}: {k} empty')
            if 'printed_axis' in r:
                if r['printed_axis'] not in AXES:
                    raise ValueError(f'{code}: unknown axis {r["printed_axis"]!r}')
                r['axis'] = AXES[r['printed_axis']]
            # right page: the rows whose height falls inside the cell of the skill.
            # Usually it is one; when there are several, they stay in order as explanation/examples pairs.
            rows_r = [(da, db) for da, db in cells_r if a - 2 <= (da + db) / 2 < b + 2]
            for da, db in rows_r:
                if da < a - 2 or db > b + 2:
                    raise ValueError(f'{code}: right cell {da:.0f}-{db:.0f} goes beyond the left one {a:.0f}-{b:.0f}')
            if len(rows_r) > 1:
                REVIEW.append(f'{code}: {len(rows_r)} linhas de explicação/exemplos para uma habilidade (PDF {pr})')
            r['details'] = []
            for da, db in rows_r:
                det = {}
                if len(cols_r) == 2:
                    det['explanation'] = structured_text(group_lines(inside(ws_r, *cols_r[0], da, db)), f'PDF {pr}')
                det['examples'] = structured_text(group_lines(inside(ws_r, *cols_r[-1], da, db)), f'PDF {pr}')
                r['details'].append(det)
            recs.append(r)
            prev = r
    return recs


# ------------------------------------------------------------ numbered lists
def numbered_list(pn, expected):
    """Items '1.', '2.'... of a text page, with the introduction (text before the 1st item)."""
    ls = group_lines([w for w in words(pn) if w['y1'] - w['y0'] < 14 and w['y0'] < 790])
    marks = [l for l in ls if re.fullmatch(r'\d+\.', l['t'].split()[0]) and l['x0'] < 140]
    items = []
    for i, m in enumerate(marks):
        end = marks[i + 1]['y0'] - 2 if i + 1 < len(marks) else 790
        body = [dict(l) for l in ls if m['y0'] - 2 <= l['y0'] < end]
        body[0]['t'] = body[0]['t'][len(m['t'].split()[0]):].strip()
        body = [l for l in body if l['t'] and l['x0'] > 140 or l is body[0]]
        items.append({'number': int(m['t'].split()[0][:-1]), 'text': running_text(body, f'PDF {pn}'),
                      'page': pn - OFFSET, 'pdf_page': pn})
    if len(items) != expected:
        raise ValueError(f'PDF {pn}: {len(items)} items, expected {expected}')
    intro = [l for l in ls if l['x0'] > 125 and (not marks or l['y0'] < marks[0]['y0'] - 2) and l['y0'] > 360]
    return items, running_text(intro, f'PDF {pn}')


def main():
    recs = extract()
    premises, intro_ei = numbered_list(5, 4)
    comp_ef, _ = numbered_list(15, 7)
    comp_em, _ = numbered_list(65, 7)
    # EM competence: the k-th distinct cell of the table is competence k of the list
    # (PDF 65). The text of the cell is not always equal to that of the list; the difference is recorded.
    order = []
    for r in recs:
        if r['stage'] == 'EM' and r['competence_text'] not in order:
            order.append(r['competence_text'])
    if len(order) != len(comp_em):
        raise ValueError(f'{len(order)} competences in the EM table, {len(comp_em)} in the list')
    for k, t in enumerate(order, 1):
        listed = comp_em[k - 1]['text']
        if t != listed:
            REVIEW.append(f'competência {k} do EM: texto do quadro difere da lista da PDF 65')
    for r in recs:
        if r['stage'] == 'EM':
            r['competence'] = order.index(r['competence_text']) + 1
    # Completeness, counted independently on the text layer: every occurrence of a
    # code in parentheses in the PDF must be in the records, none missing and none extra.
    printed = Counter(re.findall(r'\((E[IFM]\d{2}CO\d{2,3})\)', FULL_TEXT))
    extracted = Counter(r.get('printed_code', r['code']) for r in recs)
    if printed != extracted:
        raise ValueError(f'completeness: missing {printed - extracted}, extra {extracted - printed}')
    out = {
        'source': {'file': Path(PDF).name, 'sha256': hashlib.sha256(Path(PDF).read_bytes()).hexdigest(),
                   'pdf_pages': doc.page_count, 'metadata': doc.metadata},
        'ei_premises': {'introduction': intro_ei, 'items': premises},
        'ef_competences': comp_ef,
        'em_competences': comp_em,
        'objectives': recs,
        'hyphenation': HYPHENATION,
        'review': REVIEW,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    c = Counter(r['stage'] for r in recs)
    print(f"completeness: {sum(printed.values())} of {sum(printed.values())} printed codes")
    print(f"{len(recs)} objectives {dict(c)}; premises {len(premises)}; competences EF {len(comp_ef)}, EM {len(comp_em)}")
    print(f"hyphenation: {Counter(h['decision'] for h in HYPHENATION)}")
    for x in REVIEW:
        print('review:', x)


if __name__ == '__main__':
    main()
