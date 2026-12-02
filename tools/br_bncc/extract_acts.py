"""Extracts the normative acts that establish, ground or regulate the frameworks in this repository.

Usage:
    python -P tools/br_bncc/extract_acts.py   ->  data/br/normative-acts.json

Only the acts in the manifest that deal with the BNCC: the resolutions that establish it
or set norms on it, the opinions those resolutions are based on, and the DCNEM 2024.
Other legislation is out of scope.

Nothing is typed. The ACTS table declares, for each act, the file and the page of each
field; the value comes from the page text (whitespace normalised) through the patterns
below. The LINKS table declares the link between each act and a framework, with the page
and the printed excerpt that support it; the excerpt must be on the page and contain the
verb of the relation. The extractor fails if a pattern does not match exactly once, if
the extracted identifier differs from the declared one, if an excerpt is not on the page
or if the file hash differs from the manifest.

Field names (the keys of PATTERNS) are recorded in the evidence, so they stay in the
language of the documents, like every other value.

Declared derivations (the only ones):
- in force "na data de sua publicação" = gazette date of the resolution itself;
- LexML URN of the resolutions by the rule
  urn:lex:br:conselho.nacional.educacao;<collegiate body>:resolucao:<act date>;<number>.
  Opinions have no URN.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import pymupdf as fitz

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / 'sources' / 'br-bncc'
OUTPUT = ROOT / 'data' / 'br' / 'normative-acts.json'

# --- Patterns (applied to the page text with whitespace normalised) -----------------------

LONG_DATE = r'\d{1,2}º? (?:de|DE) [A-Za-zÇç]+ (?:de|DE) \d{4}'
SLASH_DATE = r'\d{1,2}/\d{1,2}/\d{4}'
PATTERNS = {
    # resolution
    'cabecalho': rf'RESOLUÇÃO (?:CNE/C(?:P|EB) )?Nº (?P<number>\d+), DE (?P<act_date>{LONG_DATE}) \(\*\)',
    'orgao': r'CONSELHO NACIONAL DE EDUCAÇÃO (?P<body>CONSELHO PLENO|CÂMARA DE EDUCAÇÃO BÁSICA) ',
    'ementa': r'\(\*\) (?P<summary>.+?) (?:O Presidente|A Presidente|A PRESIDENTA)',
    'dou': (r'\(\*\) Resolução CNE/C(?:P|EB) \d+/\d{4}\. Diário Oficial da União, Brasília, '
            rf'(?P<gazette_date>{LONG_DATE}), Seção (?P<gazette_section>\d+), pp?\. (?P<gazette_page>\d+(?: a \d+)?)\.'),
    'vigencia': rf'Esta Resolução entra(?:rá)? em vigor (?P<in_force>na data de sua publicação|em {LONG_DATE})',
    'fundamento': (r'Parecer (?P<b_body>CNE/C(?:P|EB)) nº (?P<b_number>\d+)'
                   r'(?:/|, de \d{1,2} de [a-zç]+ de )(?P<b_year>\d{4}), homologad'),
    # opinion
    'homologacao': (r'PARECER HOMOLOGADO (?P<approval_instrument>Portaria n° [\d.]+|Despacho do Ministro), '
                    rf'publicad[ao] no D\.O\.U\. de (?P<approval_gazette_date>{SLASH_DATE}), '
                    r'Seção (?P<approval_gazette_section>\d+), Pág\. (?P<approval_gazette_page>\d+)\.'),
    'identificacao': (r'PARECER CNE/(?P<collegiate>CP|CEB) Nº: (?P<number>\d+)/(?P<year>\d{4}) '
                      rf'COLEGIADO: (?P=collegiate) APROVADO EM: (?P<act_date>{SLASH_DATE})'),
    'assunto': r'ASSUNTO: (?P<summary>.+?) COMISSÃO:',
    # date of the approval ordinance, printed only in the resolution the opinion grounds
    'homologacao_data': (r'Parecer <body> nº <number>/<year>, homologado pela Portaria MEC nº (?P<ordinance>[\d.]+), '
                         rf'de (?P<approval_date>{LONG_DATE}), publicada'),
}
FIELDS = {
    'resolucao': ['cabecalho', 'orgao', 'ementa', 'dou', 'vigencia', 'fundamento'],
    'parecer': ['homologacao', 'identificacao', 'assunto'],
}

# --- Declared table of acts: file and page of each field (checked on 2026-11-06) -----------

ACTS = {
    'BR-RES-CNE-CP-2-2017': {
        'file': 'resolucao-cne-cp-no-2-2017.pdf', 'type': 'resolucao',
        'pages': {'cabecalho': 1, 'orgao': 1, 'ementa': 1, 'dou': 1, 'vigencia': 12, 'fundamento': 1}},
    'BR-RES-CNE-CP-4-2018': {
        'file': 'resolucao-cne-cp-no-4-2018.pdf', 'type': 'resolucao',
        'pages': {'cabecalho': 1, 'orgao': 1, 'ementa': 1, 'dou': 1, 'vigencia': 9, 'fundamento': 1}},
    'BR-RES-CNE-CEB-1-2022': {
        'file': 'resolucao-cne-ceb-no-1-de-4-de-outubro-de-2022.pdf', 'type': 'resolucao',
        'pages': {'cabecalho': 1, 'orgao': 1, 'ementa': 1, 'dou': 1, 'vigencia': 1, 'fundamento': 1}},
    'BR-RES-CNE-CEB-2-2024': {
        'file': 'resolucao-cne-ceb-no-2-2024.pdf', 'type': 'resolucao',
        'pages': {'cabecalho': 1, 'orgao': 1, 'ementa': 1, 'dou': 1, 'vigencia': 24, 'fundamento': 1}},
    'BR-PAR-CNE-CP-15-2017': {
        'file': 'parecer-cne-cp-no-15-2017.pdf', 'type': 'parecer',
        'pages': {'homologacao': 1, 'identificacao': 1, 'assunto': 1},
        'approval_date': ('resolucao-cne-cp-no-2-2017.pdf', 1)},
    'BR-PAR-CNE-CP-15-2018': {
        'file': 'parecer-cne-cp-no-15-2018.pdf', 'type': 'parecer',
        'pages': {'homologacao': 1, 'identificacao': 1, 'assunto': 1},
        'approval_date': ('resolucao-cne-cp-no-4-2018.pdf', 1)},
    'BR-PAR-CNE-CEB-2-2022': {
        'file': 'parecer-cne-ceb-no-2-2022-aprovado-em-17-de-fevereiro-de-2022.pdf', 'type': 'parecer',
        'pages': {'homologacao': 1, 'identificacao': 1, 'assunto': 1}},
    'BR-PAR-CNE-CEB-4-2024': {
        'file': 'parecer-cne-ceb-no-4-2024.pdf', 'type': 'parecer',
        'pages': {'homologacao': 1, 'identificacao': 1, 'assunto': 1}},
}

# --- Links act -> framework, with the verb of the act itself ---------------------------------
# (act, relation, framework, stages, [(page, printed excerpt)]). The first excerpt carries the verb.
# institui:      the act establishes the framework ("instituem a Base Nacional Comum Curricular").
# define_normas: the act sets norms on the component, complementing the BNCC (Res. CNE/CEB 1/2022, art. 1º).
# anexo:         the framework is an annex of the opinion ("dos anexos ..., dos quais são parte integrante").
# relacionado:   the act deals with the stage without establishing the framework or setting norms on it (DCNEM 2024).
VERB = {'institui': 'institu', 'define_normas': 'define normas', 'anexo': 'anexos', 'relacionado': 'BNCC'}
LINKS = [
    ('BR-RES-CNE-CP-2-2017', 'institui', 'bncc-2018', ['EI', 'EF'], [
        (4, 'Art. 1º A presente Resolução e seu Anexo instituem a Base Nacional Comum Curricular (BNCC)'),
        # art. 4º applies the BNCC to Educação Básica; the EI and EF scope comes from the chapters
        # (both numbered "CAPÍTULO IV" in the PDF) and from the summary of Res. CNE/CP 4/2018
        (7, 'CAPÍTULO IV DA BNCC NA EDUCAÇÃO INFANTIL'),
        (7, 'CAPÍTULO IV DA BNCC NO ENSINO FUNDAMENTAL')]),
    ('BR-RES-CNE-CP-4-2018', 'institui', 'bncc-2018', ['EM'], [
        (3, 'Art. 1º A presente Resolução e seu Anexo “O Ensino Médio no contexto da Educação Básica” instituem '
            'a Base Nacional Comum Curricular na Etapa do Ensino Médio (BNCC-EM)')]),
    ('BR-RES-CNE-CEB-1-2022', 'define_normas', 'bncc-computacao-2022', ['EI', 'EF', 'EM'], [
        (1, 'Art. 1º A presente Resolução define normas sobre Computação na Educação Básica, em complemento '
            'à Base Nacional Comum Curricular (BNCC)'),
        (1, '§ 2º O desenvolvimento e formulação dos currículos deve considerar as tabelas de competências e '
            'habilidades anexas.')]),
    ('BR-PAR-CNE-CEB-2-2022', 'anexo', 'bncc-computacao-2022', ['EI', 'EF', 'EM'], [
        (30, 'na forma deste Parecer, do Projeto de Resolução e dos anexos (documento SEI 3247470), dos quais '
             'são parte integrante')]),
    ('BR-RES-CNE-CEB-2-2024', 'relacionado', 'bncc-2018', ['EM'], [
        (5, 'XVII - Formação Geral Básica: oferta curricular que compõe a Formação Integral e Integrada, na qual '
            'um conjunto de direitos e objetivos de aprendizagem e desenvolvimento, expressos na BNCC do Ensino '
            'Médio na forma de competências e habilidades')]),
]

MONTHS = {m: i for i, m in enumerate(['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto',
                                      'setembro', 'outubro', 'novembro', 'dezembro'], 1)}
BODY = {'CONSELHO PLENO': 'CNE/CP', 'CÂMARA DE EDUCAÇÃO BÁSICA': 'CNE/CEB'}
URN_COLLEGIATE = {'CNE/CP': 'conselho.pleno', 'CNE/CEB': 'camara.educacao.basica'}
_pages = {}


def page_text(file, n):
    if (file, n) not in _pages:
        with fitz.open(SOURCES / file) as doc:
            _pages[(file, n)] = re.sub(r'\s+', ' ', doc[n - 1].get_text()).strip()
    return _pages[(file, n)]


def match_once(ident, file, n, pattern):
    ms = list(re.finditer(pattern, page_text(file, n)))
    if len(ms) != 1:
        sys.exit(f'{ident}: the pattern matched {len(ms)} times in {file}, p. {n}: {pattern}')
    return ms[0]


def iso_date(t):
    if '/' in t:
        d, m, y = (int(x) for x in t.split('/'))
    else:
        d, m, y = re.fullmatch(r'(\d+)º? de ([a-zç]+) de (\d{4})', t.lower()).groups()
        d, m, y = int(d), MONTHS[m], int(y)
    return f'{y:04d}-{m:02d}-{d:02d}'


def source(file):
    """File, SHA-256 and URL from the manifest; the hash is checked against the file."""
    manifest = (SOURCES / 'README.md').read_text(encoding='utf-8')
    rows = re.findall(rf'^\| `{re.escape(file)}` \|.*$', manifest, re.M)
    urls = {u for l in rows for u in re.findall(r'(https?://[^ |>]+)', l)}
    shas = {s for l in rows for s in re.findall(r'`([0-9a-f]{64})`', l)}
    if len(urls) != 1 or len(shas) != 1:
        sys.exit(f'Manifest: expected one URL and one SHA-256 for {file}, found {urls} {shas}')
    actual = hashlib.sha256((SOURCES / file).read_bytes()).hexdigest()
    if actual not in shas:
        sys.exit(f'SHA-256 differs for {file}: manifest {shas}, file {actual}')
    return {'file': f'sources/br-bncc/{file}', 'sha256': actual, 'url': urls.pop()}


def extract(ident, decl):
    file, ev, v = decl['file'], [], {}
    for field in FIELDS[decl['type']]:
        n = decl['pages'][field]
        m = match_once(ident, file, n, PATTERNS[field])
        v.update(m.groupdict())
        ev.append({'field': field, 'file': f'sources/br-bncc/{file}', 'page': n, 'excerpt': m.group(0)})

    if decl['type'] == 'resolucao':
        body, number, act_date = BODY[v['body']], int(v['number']), iso_date(v['act_date'])
        year = int(act_date[:4])
        gazette = iso_date(v['gazette_date'])
        in_force = gazette if v['in_force'] == 'na data de sua publicação' else iso_date(v['in_force'][3:])
        act = {'type': 'resolucao', 'body': body, 'number': number, 'year': year,
               'title': f"Resolução {body} nº {number}, de {v['act_date'].lower().replace('º', '')}",
               'summary': v['summary'], 'act_date': act_date,
               'gazette_date': gazette, 'gazette_section': int(v['gazette_section']),
               'gazette_page': v['gazette_page'].replace(' a ', '-'),
               'in_force_from': in_force,
               'approval_instrument': None, 'approval_date': None, 'approval_gazette_date': None,
               'approval_gazette_section': None, 'approval_gazette_page': None,
               'urn_lex': f'urn:lex:br:conselho.nacional.educacao;{URN_COLLEGIATE[body]}:resolucao:{act_date};{number}',
               'based_on': [f"ato/BR-PAR-{v['b_body'].replace('/', '-')}-{v['b_number']}-{v['b_year']}"]}
    else:
        body, number, year = f"CNE/{v['collegiate']}", int(v['number']), int(v['year'])
        approval_date = None
        if 'approval_date' in decl:
            afile, an = decl['approval_date']
            p = (PATTERNS['homologacao_data'].replace('<body>', body).replace('<number>', str(number))
                 .replace('<year>', str(year)))
            m = match_once(ident, afile, an, p)
            if not v['approval_instrument'].endswith(m['ordinance']):
                sys.exit(f'{ident}: ordinance {m["ordinance"]} differs from {v["approval_instrument"]}')
            approval_date = iso_date(m['approval_date'])
            ev.append({'field': 'homologacao_data', 'file': f'sources/br-bncc/{afile}', 'page': an,
                       'excerpt': m.group(0)})
        act = {'type': 'parecer', 'body': body, 'number': number, 'year': year,
               'title': f'Parecer {body} nº {number}/{year}', 'summary': v['summary'],
               'act_date': iso_date(v['act_date']),
               'gazette_date': None, 'gazette_section': None, 'gazette_page': None, 'in_force_from': None,
               'approval_instrument': v['approval_instrument'], 'approval_date': approval_date,
               'approval_gazette_date': iso_date(v['approval_gazette_date']),
               'approval_gazette_section': int(v['approval_gazette_section']),
               'approval_gazette_page': v['approval_gazette_page'],
               'urn_lex': None, 'based_on': []}

    abbreviation = {'resolucao': 'RES', 'parecer': 'PAR'}[act['type']]
    computed = f"BR-{abbreviation}-{act['body'].replace('/', '-')}-{act['number']}-{act['year']}"
    if computed != ident:
        sys.exit(f'{ident}: the PDF {file} prints {computed}')
    return {'key': f'ato/{ident}', 'identifier': ident, **act, 'frameworks': [], 'source': source(file),
            'evidence': ev}


def main():
    acts = {i: extract(i, d) for i, d in ACTS.items()}

    for a in acts.values():
        for b in a['based_on']:
            if b.removeprefix('ato/') not in acts:
                sys.exit(f"{a['identifier']}: basis {b} is not in the ACTS table")

    for ident, rel, framework, stages, excerpts in LINKS:
        a = acts[ident]
        if VERB[rel] not in excerpts[0][1]:
            sys.exit(f'{ident}: the excerpt of the {rel} link does not carry the verb "{VERB[rel]}"')
        if rel != 'anexo' and a['type'] != 'resolucao':
            sys.exit(f'{ident}: only a resolution establishes, sets norms on or relates to a framework')
        for n, t in excerpts:
            if t not in page_text(ACTS[ident]['file'], n):
                sys.exit(f'{ident}: excerpt not found on p. {n}: {t}')
            a['evidence'].append({'field': f'curriculo:{rel}', 'file': a['source']['file'], 'page': n,
                                  'excerpt': t})
        a['frameworks'].append({'framework': framework, 'relation': rel, 'stages': stages})

    ordered = sorted(acts.values(), key=lambda a: (a['act_date'], a['identifier']))
    out = {
        'dataset': 'atos-normativos',
        'extractors': ['extract_acts.py'],
        'counts': {'acts': len(ordered), 'resolutions': sum(a['type'] == 'resolucao' for a in ordered),
                   'opinions': sum(a['type'] == 'parecer' for a in ordered),
                   'based_on': sum(len(a['based_on']) for a in ordered),
                   'framework_links': sum(len(a['frameworks']) for a in ordered)},
        'acts': ordered,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f"{out['counts']} -> {OUTPUT.relative_to(ROOT)}")


if __name__ == '__main__':
    main()
