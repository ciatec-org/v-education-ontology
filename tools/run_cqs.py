"""Runs the competency questions of the Brazil layer and checks the expected answers.

Run from the repository root:  python -P tools/run_cqs.py

Queries are the templates of docs/competency-questions/core.md, in tests/cq/*.rq, with
parameters written as $name. The cases below are the applications of docs/competency-questions/br.md.
"""
import sys
from pathlib import Path
from string import Template

from rdflib import Graph, Literal

ROOT = Path(__file__).resolve().parent.parent
CQ = ROOT / "tests" / "cq"
PREFIXES = """
PREFIX v-edu: <https://w3id.org/v-edu/core/>
PREFIX levels: <https://w3id.org/v-edu/core/levels/>
PREFIX br: <https://w3id.org/v-edu/br/>
PREFIX brl: <https://w3id.org/v-edu/br/level/>
PREFIX brs: <https://w3id.org/v-edu/br/subject/>
PREFIX br-sp: <https://w3id.org/v-edu/br-sp/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX dcterms: <http://purl.org/dc/terms/>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""
BNCC, COMPUTING, PAULISTA, PAULISTA_EM = "bncc-2018", "bncc-computacao-2022", "curriculo-paulista-2019", "curriculo-paulista-em-2020"
ITINERARIES, PARAMETERS = "referenciais-itinerarios-2018", "parametros-itinerarios-2025"
PAULISTA_DIGITAL = "curriculo-paulista-digital-2025"
MATH_TOPIC = "Representação fracionária dos números racionais: reconhecimento, significados, leitura e representação na reta numérica"
FRACTION_TOPIC = "Fração e seus significados: como parte de inteiros, resultado da divisão, razão e operador"


def load():
    g = Graph()
    for folder in sorted((ROOT / "ontology").iterdir()):
        if folder.is_dir() and folder.name != "mappings":
            for f in sorted(folder.glob("*.ttl")):
                g.parse(f, format="turtle")
    g.parse(CQ / "synthetic-replacement.ttl", format="turtle")
    return g


def run(g, name, **params):
    query = Template((CQ / f"{name}.rq").read_text(encoding="utf-8")).substitute(params)
    return [tuple(plain(v) for v in row) for row in g.query(PREFIXES + query)]


def plain(value):
    """A Python value for a result term. A literal of a datatype rdflib does not know stays a string."""
    if value is None:
        return None
    converted = value.toPython()
    return str(value) if isinstance(converted, Literal) else converted


def cases(g):
    """Yields (question, description, passed, what was found)."""
    r = run(g, "CQ01", code="EF05MA03")
    national = [text for text, framework in r if framework == BNCC]
    yield "CQ01", "text and framework of EF05MA03", (sorted(f for _, f in r) == [BNCC, PAULISTA] and len(national) == 1
                                                      and national[0].startswith("Identificar e representar frações (menores e maiores que a unidade)")), r

    r = run(g, "CQ02", code="EF05MA03")
    expected = {("BNCC_EI_EF_110518_versaofinal_site.pdf", 297, "ad623d7b33986a4e87e1441a4e675064cd30db3650b86a75caefa476e802272b"),
                ("Curriculo_Paulista-etapas-Educacao-Infantil-e-Ensino-Fundamental-ISBN.pdf", 247, "f66612bba5f7a5e282a05bdcdfaad9761f34a2097b701f02b55321f1d9ffb500")}
    yield "CQ02", "file, page and hash of EF05MA03, in each framework", set(r) == expected, r

    r1, r2, r3 = run(g, "CQ03", code="EF05MA03"), run(g, "CQ03", code="EF05MA99"), run(g, "CQ03b")
    yield "CQ03", "frameworks of a code; missing code; shared codes", r1 == [(BNCC,), (PAULISTA,)] and r2 == [] and r3 == [], (r1, r2, r3)

    r = [c for (c,) in run(g, "CQ04", level="brl:EF-5", subject="brs:MA")]
    yield "CQ04", "objectives of year 5 in Mathematics", len(r) == 25 and r[0] == "EF05MA01" and r[-1] == "EF05MA25", (len(r), r[:1], r[-1:])

    r = run(g, "CQ05")
    yield "CQ05", "objectives applying to more than one level", r == [(BNCC, 330), (COMPUTING, 21), (PAULISTA, 291), (PAULISTA_DIGITAL, 21)], r

    r = run(g, "CQ06", subject="brs:MA", level="brl:EF")
    units = sorted((n, "unidade_tematica", None) for n in ("Álgebra", "Geometria", "Grandezas e medidas", "Números", "Probabilidade e estatística"))
    yield "CQ06", "groupings of Mathematics in Ensino Fundamental, in each framework", all(
        sorted(row[1:] for row in r if row[0] == f) == units for f in (BNCC, PAULISTA)) and len(r) == 10, r

    r = run(g, "CQ07", subject="brs:MA")
    topics = {f: {t for k, t, _ in r if k == f} for f in (BNCC, PAULISTA)}
    levels = [l for f, t, l in r if f == BNCC and t == FRACTION_TOPIC]
    yield "CQ07", "content topics of Mathematics and their levels, in each framework", (
        len(topics[BNCC]) == 204 and len(topics[PAULISTA]) == 207 and levels == ["7º ano"]), ({f: len(t) for f, t in topics.items()}, levels)

    r = run(g, "CQ08", topic=MATH_TOPIC)
    yield "CQ08", "objectives addressing a content topic", r == [("EF05MA03",)], r

    r1, r2 = run(g, "CQ09", subject="brs:MA", level="brl:EF"), run(g, "CQ09b", framework=BNCC)
    yield "CQ09", "competences of Mathematics; competences of the whole framework", [o for o, _ in r1] == list(range(1, 9)) and [o for o, _ in r2] == list(range(1, 11)), (len(r1), len(r2))

    r = [c for (c,) in run(g, "CQ10", competence="bncc-2018/ce/em-mat/1")]
    yield "CQ10", "objectives developing a competence", r == [f"EM13MAT10{n}" for n in range(1, 7)], r

    r = run(g, "CQ11")
    yield "CQ11", "objectives with no competence stated", r == [(BNCC, 1397), (COMPUTING, 115), (PAULISTA, 1954), (PAULISTA_DIGITAL, 115), (PAULISTA_EM, 72), (ITINERARIES, 72)], r

    r = run(g, "CQ12", jurisdiction="br:jurisdiction")
    r2 = run(g, "CQ12", jurisdiction="br-sp:jurisdiction")
    yield "CQ12", "frameworks in force and which complements which, in Brazil and in São Paulo", (
        r == [(BNCC, None), (COMPUTING, BNCC), (PARAMETERS, BNCC), (ITINERARIES, BNCC)] and r2 == [(PAULISTA, None), (PAULISTA_DIGITAL, PAULISTA), (PAULISTA_EM, PAULISTA)]), (r, r2)

    r = run(g, "CQ13")
    expected = [(BNCC, "BR-RES-CNE-CP-2-2017", "EF"), (BNCC, "BR-RES-CNE-CP-2-2017", "EI"), (BNCC, "BR-RES-CNE-CP-4-2018", "EM"),
                (COMPUTING, "BR-RES-CNE-CEB-1-2022", "EF"), (COMPUTING, "BR-RES-CNE-CEB-1-2022", "EI"), (COMPUTING, "BR-RES-CNE-CEB-1-2022", "EM"),
                (PARAMETERS, "BR-RES-CNE-CEB-4-2025", "EM"), (ITINERARIES, "BR-POR-MEC-1432-2018", "EM")]
    yield "CQ13", "acts that established each framework, and levels", r == expected, r

    r1, r2 = run(g, "CQ14", code="EF01CO01"), [c for (c,) in run(g, "CQ14b")]
    ok = (len(r1) == 1 and r1[0][0] == 1 and r1[0][1].startswith("Objetos de um mesmo conjunto podem ser organizados e agrupados de diferentes maneiras")
          and r1[0][2].startswith("O professor pode pedir que os alunos organizem um conjunto de personagens") and r2 == ["EF07CO01", "EF15CO02", "EF15CO05"])
    yield "CQ14", "official guidance of an objective; objectives with two notes", ok, (len(r1), r2)

    r = run(g, "CQ15", scheme="<https://w3id.org/v-edu/br/level>")
    expected = [("Educação Infantil", "exact", "0"), ("Bebês (zero a 1 ano e 6 meses)", "close", "01"),
                ("Crianças bem pequenas (1 ano e 7 meses a 3 anos e 11 meses)", "close", "01"),
                ("Crianças pequenas (4 anos a 5 anos e 11 meses)", "close", "02"), ("Ensino Fundamental – Anos Iniciais", "exact", "1"),
                ("Ensino Fundamental – Anos Finais", "exact", "2"), ("Ensino Médio", "exact", "3")]
    yield "CQ15", "ISCED 2011 level of each Brazilian level", r == expected, r

    r1, r2 = run(g, "CQ16", isced="1"), run(g, "CQ16b", a="1", b="2")
    yield "CQ16", "Brazilian objectives at ISCED level 1; none spans levels 1 and 2", r1 == [(BNCC, 574), (COMPUTING, 50), (PAULISTA, 829), (PAULISTA_DIGITAL, 50)] and r2 == [], (r1, len(r2))

    yield from cq17()

    r1, r2 = run(g, "CQ18", key="example-2000/OBJ01"), run(g, "CQ18", key="example-2010/OBJ01")
    yield "CQ18", "replacement between editions (fabricated data)", r1 == [(False, "example-2010/OBJ01")] and r2 == [(True, None)], (r1, r2)

    yield from derived(g)


def derived(g):
    """The questions about a framework derived from another (ADR-0009), applied to the Currículo Paulista."""
    cases = [("EF05MA03", [("restates", "EF05MA03", BNCC)]), ("EF01CI02", [("adapts", "EF01CI02", BNCC)]),
             ("EF01CI01A", [("unfolds", "EF01CI01", BNCC)]), ("EF01AR01", [("specifiesForLevel", "EF15AR01", BNCC)]),
             ("EF02EF13*", [])]
    found = {code: run(g, "CQ21", code=code, framework=PAULISTA, codeType="br-sp:curriculoPaulistaCode") for code, _ in cases}
    yield "CQ21", "the BNCC skill each objective of São Paulo is based on, and how", all(found[c] == e for c, e in cases), found

    r = {c: run(g, "CQ21", code=c, framework=PAULISTA_EM, codeType="br-sp:curriculoPaulistaCode") for c in ("EMIFCG01", "EMIFMAT03")}
    yield "CQ21", "the skill of the formative itineraries each one of São Paulo is based on", r == {
        "EMIFCG01": [("restates", "EMIFCG01", ITINERARIES)], "EMIFMAT03": [("adapts", "EMIFMAT03", ITINERARIES)]}, r

    r = run(g, "CQ22", framework=PAULISTA_DIGITAL)
    r2 = run(g, "CQ21", code="EF01CO01", framework=PAULISTA_DIGITAL, codeType="br-sp:curriculoPaulistaCode")
    yield "CQ22", "skills of the digital complement of São Paulo by kind of relation to the BNCC Computação", (
        r == [("adapts", 5), ("restates", 136)] and r2 == [("restates", "EF01CO01", COMPUTING)]), (r, r2)

    r = run(g, "CQ27", code="EF01CO01", framework=PAULISTA_DIGITAL, codeType="br-sp:curriculoPaulistaCode")
    yield "CQ27", "skills the document suggests working together with a skill", (
        len(r) == 12 and r[0] == ("EF01CI05", PAULISTA) and ("EF01MA03", PAULISTA) in r), r

    r = run(g, "CQ09c", framework=PARAMETERS)
    yield "CQ09", "competences of the parameters of 2025 by denomination, and the skills under each kind", r == [
        ("competencia_comum", 10, 0), ("objetivo_de_aprendizagem_especifico", 21, 81)], r

    r = run(g, "CQ06b", framework=ITINERARIES)
    yield "CQ06", "groupings of the formative itineraries, by type, with the skills in each", r == [
        ("eixo_estruturante", "Empreendedorismo", 18), ("eixo_estruturante", "Investigação Científica", 18),
        ("eixo_estruturante", "Mediação e Intervenção Sociocultural", 18), ("eixo_estruturante", "Processos Criativos", 18),
        ("itinerario_formativo", "Formação Técnica e Profissional", 12),
        ("itinerario_formativo", "Área de Ciências Humanas e Sociais Aplicadas", 12),
        ("itinerario_formativo", "Área de Ciências da Natureza e suas Tecnologias", 12),
        ("itinerario_formativo", "Área de Linguagens e suas Tecnologias", 12),
        ("itinerario_formativo", "Área de Matemática e suas Tecnologias", 12)], r

    r = run(g, "CQ22", framework=PAULISTA)
    r2 = run(g, "CQ22", framework=PAULISTA_EM)
    yield "CQ22", "objectives of São Paulo by kind of relation to the BNCC, in each volume", (
        r == [("adapts", 569), ("restates", 505), ("specifiesForLevel", 296), ("unfolds", 455)]
        and r2 == [("adapts", 6), ("restates", 243), ("unfolds", 16)]), (r, r2)

    r = [c for (c,) in run(g, "CQ23", framework=PAULISTA, codeType="br-sp:curriculoPaulistaCode")]
    unmarked = [c for c in r if not c.endswith("*")]
    yield "CQ23", "objectives of São Paulo based on no BNCC skill", len(r) == 138 and unmarked == ["EF01LP27", "EF05CI14", "EI01TS04"], (len(r), unmarked)

    r = [c for (c,) in run(g, "CQ24", framework=PAULISTA, stages="brl:EI brl:EF")]
    r2 = [c for (c,) in run(g, "CQ24", framework=PAULISTA_EM, stages="brl:EM")]
    yield "CQ24", "BNCC skills reached by no objective of São Paulo, in each volume", r == ["EF03CI10"] and r2 == [], (r, r2)

    r = run(g, "CQ25", framework=BNCC)
    yield "CQ25", "frameworks derived from the BNCC, and where each is in force", r == [(PAULISTA, "BR-SP", "BR"), (PAULISTA_EM, "BR-SP", "BR")], r

    r = run(g, "CQ26", framework=PAULISTA)
    yield "CQ26", "groupings and content topics of São Paulo based on one of the BNCC, and not", r == [
        ("content topic", False, 302), ("content topic", True, 496), ("grouping", False, 16), ("grouping", True, 101)], r

    r = run(g, "CQ26", framework=PAULISTA_EM)
    yield "CQ26", "the same, for Ensino Médio, where the BNCC states no content topic", r == [
        ("content topic", False, 643), ("grouping", False, 7), ("grouping", True, 13)], r

    r = [c for (c,) in run(g, "CQ10b", competence="curriculo-paulista-em-2020/ce/em-lgg/7", codeType="br-sp:curriculoPaulistaCode")]
    yield "CQ10", "objectives of São Paulo developing a competence, Portuguese among them", (
        len(r) == 23 and r[:4] == ["EM13LGG701", "EM13LGG702", "EM13LGG703", "EM13LGG704"]), r


def cq17():
    """Exports year 5 of Mathematics to both targets and checks the result."""
    import json
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        outputs = {}
        for fmt, name in (("ctdl-asn", "out.ttl"), ("case", "out.json")):
            path = Path(tmp) / name
            subprocess.run([sys.executable, "-P", str(ROOT / "tools" / "export.py"), "--format", fmt, "--framework", BNCC,
                            "--level", "EF-5", "--subject", "MA", "--out", str(path)], check=True, capture_output=True)
            outputs[fmt] = path.read_text(encoding="utf-8")
    ceasn = "https://purl.org/ctdlasn/terms/"
    out = Graph().parse(data=outputs["ctdl-asn"], format="turtle")
    used = {str(x)[len(ceasn):] for triple in out for x in triple if str(x).startswith(ceasn)}
    mapped = set()
    for line in (ROOT / "ontology" / "mappings" / "core-ctdl-asn.sssom.tsv").read_text(encoding="utf-8").splitlines():
        if not line.startswith("#") and "	ceasn:" in line:
            mapped.add(line.split("	")[3][len("ceasn:"):])
    structural = {"Competency", "CompetencyFramework", "hasChild", "hasTopChild", "isTopChildOf", "inLanguage"}  # the tree and the container
    codes = sorted(str(o) for o in out.objects(None, out.namespace_manager.expand_curie("ceasn:codedNotation")))
    unmapped = used - mapped - structural
    yield "CQ17", "CTDL-ASN export of year 5 of Mathematics uses only mapped terms", len(codes) == 25 and "EF05MA03" in codes and not unmapped, (len(codes), sorted(unmapped))

    package = json.loads(outputs["case"])
    coded = [i for i in package["CFItems"] if i.get("humanCodingScheme")]
    schema_file = ROOT / "benchmarks" / "_local" / "case" / "case-v1p1-cfpackage-schema.json"
    if not schema_file.exists():
        yield "CQ17", "CASE export validates against the official schema", None, "the official schema is not in this checkout (benchmarks/_local/case)"
        return
    from jsonschema import Draft202012Validator, FormatChecker
    errors = list(Draft202012Validator(json.loads(schema_file.read_text(encoding="utf-8")), format_checker=FormatChecker()).iter_errors(package))
    yield "CQ17", "CASE export of year 5 of Mathematics validates against the official schema", len(coded) == 25 and not errors, (len(coded), [e.message[:100] for e in errors[:3]])


def main():
    g = load()
    print(f"triples loaded: {len(g)}")
    failed = pending = 0
    for question, description, passed, found in cases(g):
        if passed is None:
            pending += 1
            print(f"PENDING {question}  {description}: {found}")
        elif passed:
            print(f"ok      {question}  {description}")
        else:
            failed += 1
            print(f"FAIL    {question}  {description}\n        found: {str(found)[:600]}")
    print(f"failed: {failed}, pending: {pending}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
