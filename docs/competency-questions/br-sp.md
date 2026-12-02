# Competency questions: State of São Paulo

The templates of [core.md](core.md) applied to the Currículo Paulista, the curriculum of the State of São Paulo, derived from the BNCC. It is three frameworks: Educação Infantil and Ensino Fundamental (2019), Ensino Médio (2020), and the complement on digital and media education (2025), derived from the BNCC Computação. Applied questions and expected answers are in `pt-BR`.

Expected answers were computed from the extraction of the official document in `sources/br-sp/` and from its links to the BNCC, which follow the rule the document itself states for its codes and, for groupings and knowledge objects, the equality of names ([ADR-0010](../decisions/0010-groupings-and-topics-of-derived-frameworks.md)).

Run them with `python -P tools/run_cqs.py`. All pass.

## H. Frameworks derived from another

| # | Applied question | Expected answer |
|---|---|---|
| CQ21 | Em qual habilidade da BNCC se baseia cada uma destas habilidades do Currículo Paulista, e como: `EF05MA03`, `EF01CI02`, `EF01CI01A`, `EF01AR01`, `EF02EF13*`? | `EF05MA03` reafirma a `EF05MA03` da BNCC. `EF01CI02` adapta a `EF01CI02`. `EF01CI01A` desdobra a `EF01CI01`. `EF01AR01` especifica para o 1º ano a `EF15AR01`. `EF02EF13*` não se baseia em nenhuma. |
| CQ22 | Quantas habilidades do Currículo Paulista mantêm cada tipo de relação com a BNCC? | Reafirma: 505. Adapta: 569. Desdobra: 455. Especifica para o ano: 296. Nove habilidades desdobram e especificam ao mesmo tempo. |
| CQ22 | E no volume do Ensino Médio? | Reafirma: 243 (174 da BNCC e 69 dos itinerários formativos). Adapta: 6 (3 e 3). Desdobra: 16. |
| CQ21 | Em qual habilidade se baseiam `EMIFCG01` e `EMIFMAT03` do Currículo Paulista? | Nas de mesmo código dos Referenciais para os Itinerários Formativos: a primeira reafirma, a segunda adapta. |
| CQ23 | Quais habilidades do Currículo Paulista não se baseiam em nenhuma habilidade da BNCC? | 138: as 135 marcadas com asterisco, e três sem marca: `EF01LP27`, `EF05CI14` e `EI01TS04`. |
| CQ24 | Quais habilidades da BNCC, na Educação Infantil e no Ensino Fundamental, não são alcançadas por nenhuma habilidade do Currículo Paulista? | Uma: `EF03CI10`. |
| CQ24 | E no Ensino Médio? | Nenhuma: as 183 são alcançadas. |
| CQ25 | Quais documentos curriculares derivam da BNCC, e onde cada um vigora? | Os dois volumes do Currículo Paulista, no Estado de São Paulo (`BR-SP`), dentro do Brasil. |
| CQ22 | E no complemento de Educação Digital e Midiática, em relação à BNCC Computação? | Reafirma: 136. Adapta: 5. As 141 habilidades da BNCC Computação são alcançadas. |
| CQ27 | Com quais habilidades o complemento sugere trabalhar a `EF01CO01`? | Com 12 habilidades do 1º ano do primeiro volume, de História, Língua Portuguesa, Matemática, Ciências e Geografia, entre elas `EF01MA03` e `EF01CI05`. |
| CQ26 | Quantos agrupadores e objetos de conhecimento do Currículo Paulista se baseiam em um da BNCC, e quantos não? | Agrupadores: 101 se baseiam, 16 não. Objetos de conhecimento: 496 se baseiam, 302 não. |
| CQ26 | E no Ensino Médio? | Agrupadores: 13 se baseiam (9 da BNCC e os 4 eixos estruturantes dos itinerários), 7 não. Objetos de conhecimento: 643, nenhum se baseia, porque a BNCC não os traz nessa etapa. |

## Questions of the other sections

With two frameworks using the same codes and the same organisers, these answers of [br.md](br.md) now show more than one framework:

| # | Applied question | Expected answer |
|---|---|---|
| CQ01 | Qual é o texto da habilidade de código `EF05MA03`, e a qual documento curricular ela pertence? | Duas habilidades: uma da BNCC 2018 e uma do Currículo Paulista, cada uma com o seu texto. |
| CQ03 | Em quais documentos curriculares existe o código `EF05MA03`? | Na BNCC 2018 e no Currículo Paulista. |
| CQ10 | Quais habilidades do Currículo Paulista desenvolvem a competência específica 7 de Linguagens no Ensino Médio? | 23: `EM13LGG701` a `EM13LGG704` e 19 de Língua Portuguesa. |
| CQ12 | Quais documentos curriculares vigoram no Estado de São Paulo, e qual complementa qual? | Os três documentos; o do Ensino Médio e o de Educação Digital e Midiática complementam o primeiro. |
| CQ06 | Quais agrupadores organizam Matemática no Ensino Fundamental, e como se aninham? | Em cada documento, as mesmas cinco unidades temáticas, sem aninhamento. |
| CQ07 | Quais objetos de conhecimento Matemática trata, e em quais anos cada um aparece? | 204 na BNCC e 207 no Currículo Paulista. |
| CQ16 | Quais habilidades do Currículo Paulista estão no nível 1 da ISCED? | 829. |
