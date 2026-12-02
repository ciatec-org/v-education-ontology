# Competency questions: Brazil

The templates of [core.md](core.md) applied to the Brazilian national curriculum. Applied questions and expected answers are in `pt-BR`, the language of the source.

Expected answers were computed from the deterministic extraction of the two official documents in `sources/br-bncc/`: BNCC 2018 and BNCC Computing 2022.

Run them with `python -P tools/run_cqs.py`. All pass. CQ17 exports year 5 of Mathematics to both targets; its CASE part needs the official schema, which is kept outside the repository.

## A. Find and check an item

| # | Applied question | Expected answer |
|---|---|---|
| CQ01 | Qual é o texto da habilidade de código `EF05MA03`, e a qual documento curricular ela pertence? | "Identificar e representar frações (menores e maiores que a unidade), associando-as ao resultado de uma divisão ou à ideia de parte de um todo, utilizando a reta numérica como recurso." BNCC 2018. |
| CQ02 | De qual arquivo, página e hash vem a habilidade `EF05MA03`? | `BNCC_EI_EF_110518_versaofinal_site.pdf`, página 297 do PDF, com o hash registrado em `sources/br-bncc/`. |
| CQ03 | Em quais documentos curriculares existe o código `EF05MA03`? E o código `EF05MA99`? | `EF05MA03`: na BNCC 2018 e, desde que foi carregado, no Currículo Paulista ([br-sp.md](br-sp.md)). `EF05MA99`: em nenhum. Nenhum código é comum à BNCC 2018 e à BNCC Computação. |

## B. Navigate the structure

| # | Applied question | Expected answer |
|---|---|---|
| CQ04 | Quais habilidades valem para o 5º ano em Matemática? | 25 habilidades, de `EF05MA01` a `EF05MA25`. |
| CQ05 | Quais habilidades valem para mais de um ano? | 351 no Ensino Fundamental: 330 na BNCC 2018 e 21 na BNCC Computação. |
| CQ06 | Quais agrupadores organizam Matemática no Ensino Fundamental, e como se aninham? | Cinco unidades temáticas, sem aninhamento: Álgebra, Geometria, Grandezas e medidas, Números, Probabilidade e estatística. |
| CQ07 | Quais objetos de conhecimento Matemática trata, e em quais anos cada um aparece? | 204 objetos. Por exemplo, "Fração e seus significados: como parte de inteiros, resultado da divisão, razão e operador" aparece só no 7º ano. |
| CQ06 | Quais agrupadores organizam as habilidades dos itinerários formativos? | Quatro eixos estruturantes, com 18 habilidades cada: Investigação Científica, Processos Criativos, Mediação e Intervenção Sociocultural, Empreendedorismo. E cinco itinerários, com 12 cada: as quatro áreas e a Formação Técnica e Profissional. |
| CQ08 | Quais habilidades tratam do objeto de conhecimento "Representação fracionária dos números racionais: reconhecimento, significados, leitura e representação na reta numérica"? | Só `EF05MA03`. |

## C. Competences

| # | Applied question | Expected answer |
|---|---|---|
| CQ09 | Quais competências específicas tem a área de Matemática no Ensino Fundamental? Quais competências valem para o documento inteiro? | 8 competências específicas de Matemática no Ensino Fundamental; 10 competências gerais da BNCC 2018. |
| CQ09 | Quantas competências os Parâmetros Nacionais para os Itinerários (2025) trazem, e quantas habilidades as desenvolvem? | 10 competências comuns, sem habilidades próprias, e 21 objetivos de aprendizagem específicos das áreas, com 81 habilidades. |
| CQ10 | Quais habilidades desenvolvem a competência específica 1 de Matemática do Ensino Médio? | Seis: de `EM13MAT101` a `EM13MAT106`. |
| CQ11 | Quais habilidades e objetivos não têm competência declarada pela norma? | 1.512 na BNCC e na BNCC Computação: toda a Educação Infantil e todo o Ensino Fundamental (1.397 e 115). E as 72 habilidades dos itinerários formativos, que a Portaria associa às competências gerais em conjunto. |

## D. Frameworks and acts

| # | Applied question | Expected answer |
|---|---|---|
| CQ12 | Quais documentos curriculares vigoram no Brasil, e qual complementa qual? | BNCC 2018, BNCC Computação 2022, os Referenciais para os Itinerários Formativos (2018) e os Parâmetros Nacionais para os Itinerários Formativos de Aprofundamento (2025); os três últimos complementam a primeira. |
| CQ13 | Qual ato instituiu cada documento, e para quais etapas? | BNCC 2018: Resolução CNE/CP 2/2017 (Educação Infantil e Ensino Fundamental) e Resolução CNE/CP 4/2018 (Ensino Médio). BNCC Computação: Resolução CNE/CEB 1/2022, nas três etapas. Referenciais para os Itinerários Formativos: Portaria MEC 1.432/2018, no Ensino Médio. Parâmetros Nacionais para os Itinerários: Resolução CNE/CEB 4/2025, no Ensino Médio. |
| CQ14 | Que orientação oficial acompanha a habilidade `EF01CO01`? | Uma orientação, com explicação que começa por "Objetos de um mesmo conjunto podem ser organizados e agrupados de diferentes maneiras" e exemplos que começam por "O professor pode pedir que os alunos organizem um conjunto de personagens". Três habilidades têm duas orientações: `EF07CO01`, `EF15CO02`, `EF15CO05`. |

## E. International connection

| # | Applied question | Expected answer |
|---|---|---|
| CQ15 | A qual nível da ISCED 2011 corresponde cada etapa brasileira? | Educação Infantil, grupos etários 1 e 2: 010 (aproximado). Grupo etário 3: 020 (aproximado). Ensino Fundamental, anos iniciais: 100. Anos finais: 244. Ensino Médio: 344. |
| CQ16 | Quais habilidades brasileiras estão no nível 1 da ISCED? | 624: 574 na BNCC 2018 e 50 na BNCC Computação. Nenhuma habilidade atravessa os níveis 1 e 2. |
| CQ17 | Qual é a representação em CTDL-ASN da habilidade `EF05MA03`, e a BNCC 2018 pode ser exportada como pacote CASE? | A habilidade tem representação em CTDL-ASN; a exportação da BNCC 2018 é válida no esquema do CASE 1.1. |

## F. Change over time

| # | Applied question | Expected answer |
|---|---|---|
| CQ18 | Uma habilidade está em vigor? Se não, qual a substituiu? | Exemplo fabricado, porque a BNCC só tem uma edição: de duas habilidades, uma obsoleta e substituída pela outra, a primeira não está em vigor e aponta para a segunda. |

## G. Pending

CQ19 and CQ20 have no Brazilian application yet. They need general content topics, a vocabulary of cognitive processes and, for CQ19, a second jurisdiction.
