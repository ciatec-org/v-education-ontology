"""Assembles the canonical set of the BNCC Computação (annex to Parecer CNE/CEB 2/2022).

Usage:
    python -P tools/br_bncc/assemble_computing.py   ->  data/br/bncc-computacao-2022.json

Inputs: data/br/bncc-computacao-2022-tables.json (extract_computing.py) and
data/br/normative-acts.json (the acts linked to the framework enter as a reference). The source
(file, SHA-256, URL) comes from sources/br-bncc/README.md and is checked against the
file and against the extraction. Method in tools/br_bncc/METHOD.md.

Same schema as the other BNCC frameworks in data/br, with the particularities of Computing:
- premises of EI and competences of EF and EM are specific competences
  (scopes ei-co, ef-co, em-co); in EM, the skill points to the competence;
  when the EM table prints the competence with another text, it stays in table_text;
- groupings: axis (EI and EF) and general statement without code (final years), the
  latter with the axis as parent;
- knowledge object in two levels in the final years: the sub-object points to the
  object in parent; the skill points to the finest level;
- explanation and examples in guidance_notes, in printed order (a skill may have two);
- "(cont.)" at the end of an object, sub-object or statement marks a page continuation
  and leaves the identity and the name.
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'data' / 'br'
F = 'bncc-computacao-2022'
COMPLEMENTS = 'bncc-2018'
SUBJ = 'CO'
CONT = re.compile(r'\s*\(cont\.\)$')
TYPE = {'EI': 'objetivo_de_aprendizagem', 'EF': 'habilidade', 'EM': 'habilidade'}
YEARS = {'15': [1, 2, 3, 4, 5], '69': [6, 7, 8, 9], '13': [1, 2, 3]}  # EM13 = 1st to 3rd grade, as in bncc-2018


def slug(t, n=60):
    """Slug cut at a word boundary: the words that start within the first n characters stay whole."""
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    end = s.find('-', n)
    return s if end < 0 else s[:end]


def source(q):
    name = q['source']['file']
    man = (ROOT / 'sources' / 'br-bncc' / 'README.md').read_text(encoding='utf-8')
    url = re.findall(rf'^\| `{re.escape(name)}` \|[^\n]*?<(https?://[^ |>]+)> \|', man, re.M)
    sha = re.findall(rf'^\| `{re.escape(name)}` \|[^\n]*?`([0-9a-f]{{64}})`', man, re.M)
    if len(url) != 1 or len(sha) != 1:
        sys.exit(f'README: expected one URL and one SHA-256 for {name}, found {url} {sha}')
    path = ROOT / 'sources' / 'br-bncc' / name
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if not (sha[0] == actual == q['source']['sha256']):
        sys.exit(f'SHA-256 mismatch: README {sha[0]}, file {actual}, extraction {q["source"]["sha256"]}')
    return {'file': f'sources/br-bncc/{name}', 'sha256': actual, 'url': url[0]}


def years(code):
    if code[:2] == 'EI':
        return []
    dd = code[2:4]
    return YEARS.get(dd, [int(dd)])


def acts_of_framework(f):
    """References to the acts linked to the framework, from data/br/normative-acts.json."""
    a = json.loads((D / 'normative-acts.json').read_text(encoding='utf-8'))
    r = [{'act': x['key'], 'relation': c['relation'], 'stages': c['stages']}
         for x in a['acts'] for c in x['frameworks'] if c['framework'] == f]
    if not r:
        sys.exit(f'{f}: no act in data/br/normative-acts.json')
    return r


def main():
    q = json.loads((D / f'{F}-tables.json').read_text(encoding='utf-8'))

    sc = []
    for scp, stage, items, label in [('ei-co', 'EI', q['ei_premises']['items'], 'premissa'),
                                     ('ef-co', 'EF', q['ef_competences'], 'competencia'),
                                     ('em-co', 'EM', q['em_competences'], 'competencia')]:
        for i in items:
            sc.append({'key': f'{F}/ce/{scp}/{i["number"]}', 'scope': scp, 'stage': stage, 'area': None,
                       'subject': SUBJ, 'denomination': label, 'number': i['number'], 'text': i['text'],
                       'table_text': None, 'pdf_page': i['pdf_page']})
    sc_by_key = {c['key']: c for c in sc}

    grps, objs = {}, {}

    def grp(stage, type_, name, parent=None):
        gid = f'{F}/org/{stage.lower()}-{SUBJ.lower()}/{type_.replace("_", "-")}/{slug(name)}'
        o = grps.setdefault(gid, {'key': gid, 'type': type_, 'stage': stage, 'subject': SUBJ, 'name': name,
                                  'parent': parent})
        if o['name'] != name or o['parent'] != parent:
            sys.exit(f'grouping collision: {gid}')
        return gid

    def obj(stage, grp_id, text, parent=None):
        base = f'{F}/oc/{stage.lower()}-{SUBJ.lower()}/' + (parent.rsplit('/', 1)[1] + '/' if parent else '')
        oid, k = base + slug(text), 2
        while oid in objs and (objs[oid]['text'], objs[oid]['parent']) != (text, parent):
            oid, k = f'{base}{slug(text)}-{k}', k + 1
        o = objs.setdefault(oid, {'key': oid, 'stage': stage, 'subject': SUBJ, 'text': text, 'parent': parent,
                                  'groupings': []})
        if grp_id not in o['groupings']:
            o['groupings'].append(grp_id)
        return oid

    objectives = []
    for x in q['objectives']:
        code, stage = x['code'], x['stage']
        if code[:2] != stage or code[4:6] != SUBJ:
            sys.exit(f'{code}: unexpected stage or subject')
        h = {'key': f'{F}/{code}', 'code': code, 'printed_code': x.get('printed_code'), 'type': TYPE[stage],
             'text': x['text'], 'stage': stage, 'years': years(code), 'age_range': None, 'sequence': int(code[6:]),
             'pdf_page': x['pdf_page'], 'groupings': [], 'knowledge_objects': [], 'specific_competences': [],
             'area': None, 'subject': SUBJ, 'note': None}
        if stage == 'EI':
            h['age_group'] = code[2:4]
        if stage in ('EI', 'EF'):
            axis = grp(stage, 'eixo', x['axis'])
            h['groupings'].append(axis)
            if 'general_statement' in x:
                h['groupings'].append(grp(stage, 'enunciado_geral', CONT.sub('', x['general_statement']), axis))
            if 'knowledge_object' in x:
                o = obj(stage, axis, CONT.sub('', x['knowledge_object']))
                if 'sub_object' in x:
                    o = obj(stage, axis, CONT.sub('', x['sub_object']), o)
                h['knowledge_objects'] = [o]
            elif stage == 'EF':
                sys.exit(f'{code}: EF skill without a knowledge object')
        else:
            c = sc_by_key.get(f'{F}/ce/em-co/{x["competence"]}')
            if c is None:
                sys.exit(f'{code}: nonexistent competence {x["competence"]}')
            if x['competence_text'] != c['text']:
                if c['table_text'] not in (None, x['competence_text']):
                    sys.exit(f'{code}: two table texts for competence {c["number"]}')
                c['table_text'] = x['competence_text']
            h['specific_competences'] = [c['key']]
        h['guidance_notes'] = [{'explanation': d.get('explanation'), 'examples': d.get('examples'),
                                'pdf_page': x['pdf_page_right']} for d in x['details']]
        if not h['guidance_notes'] or any(not (o['explanation'] or o['examples']) for o in h['guidance_notes']):
            sys.exit(f'{code}: empty explanation and examples row')
        objectives.append(h)

    objectives.sort(key=lambda h: h['code'])
    if len({h['code'] for h in objectives}) != len(objectives):
        sys.exit('repeated code')

    out = {
        'framework': F, 'title': q['source']['metadata']['title'], 'status': 'vigente', 'complements': COMPLEMENTS,
        'acts': acts_of_framework(F), 'source': source(q),
        'extractors': ['extract_computing.py', 'assemble_computing.py'],
        'counts': {'general_competences': 0, 'specific_competences': len(sc), 'groupings': len(grps),
                   'knowledge_objects': len(objs), 'objectives': len(objectives),
                   'guidance_notes': sum(len(h['guidance_notes']) for h in objectives)},
        'general_competences': [],
        'specific_competences': sc,
        'groupings': sorted(grps.values(), key=lambda o: o['key']),
        'knowledge_objects': sorted(objs.values(), key=lambda o: o['key']),
        'objectives': objectives,
    }
    (D / f'{F}.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(out['counts'])


if __name__ == '__main__':
    main()
