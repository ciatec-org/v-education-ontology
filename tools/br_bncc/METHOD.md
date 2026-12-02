# Extraction method

Rules for every extraction in this repository. The extractors apply them in code; exceptions checked by hand live in maps declared at the top of each extractor (checked hyphens, visual corrections, printed codes…), each with the page that was checked.

## 1. General rule

**What the page prints is what the data carries**, including the document's own errors. Nothing is corrected to make it "right". When the PDF text layer differs from the printed page, the printed page prevails, checked on the rendered image (`view_page.py`). Whatever is odd in a document is recorded in section 4.

## 2. Common rules

| Case | Rule |
|---|---|
| **Table** | Rebuilt from the page geometry: columns from the vertical rules or the position of the headers, rows from the horizontal rules, double pages aligned by height. Nothing is typed by hand. |
| **Bands** (field of practice, axis) | Each item gets the nearest band above it; the descriptive text of the band is kept as a quotation. |
| **Hyphen at the end of a line** | Decided by the document's own lexicon: if the word appears hyphenated in the middle of a line, the hyphen stays; if it appears without, the hyphen goes. With no evidence in the document, the word is checked on the image and added to the map of checked hyphens at the top of the extractor. A compound word split with a repeated hyphen ("reelaborando-/-as") becomes a single hyphen. |
| **Slash at the end of a line** | Joined without a space ("tema/" + "assunto" = "tema/assunto"). |
| **Split web address** | Joined without a space, keeping the break character. Addresses stay as printed, not accessed and not verified. |
| **Superscripts** | As printed: `cm³`, `ax²`. |
| **Ligatures and control characters** | `ﬁ`/`ﬂ` become `fi`/`fl`; control characters and Unicode separators become a space or are dropped. |
| **Paragraphs and lists** (long cells) | A vertical gap larger than 1.5 line spacing opens a paragraph; a line that starts with a list marker, or whose first word would have fitted on the previous line, is a real break; otherwise the sentence continues. Limit: a break flush with the margin and without a marker is lost (the layout changes, the text does not). |
| **Code as identity** | The official code is an attribute. The id is our own and stable (`<framework>/<path>`). |
| **Prose** | Left out: introduction, area and component texts, transitions. Every official list and table is included. |

## 3. Checks

Every extraction passes four checks before entering `data/br/`:

1. **Independent completeness:** the code occurrences counted directly in the PDF text layer match the extracted records, with none missing and none extra.
2. **Visual check** of each exception, with `view_page.py`; the page is recorded in the extractor's map.
3. **Determinism:** running twice produces the same file, byte for byte.
4. **Only against the official source:** the comparison is always with the MEC PDF listed in `sources/br-bncc/README.md`, never with third-party extractions.

The extractor **fails** (instead of guessing) when something is unexpected: a cell without a code, two codes in one cell, an unknown axis, the wrong number of items in a list.

## 4. Particularities by document

### BNCC final version (EI, EF and EM): `extract_codes.py`, `extract_tables.py`, `extract_upper_secondary.py`

| Case | Decision |
|---|---|
| `EF09GE01)` printed without the opening parenthesis | recognised as `EF09GE01` |
| π lost in the text layer of EF07MA33 (PDF 311) | the printed page prevails: "o número π como a razão" |
| Hyphen with no evidence in the document: "gráfico-espacial" (EF69LP48) and "pós-escrita" (Língua Inglesa, 8º ano) | checked on the image: the hyphen belongs to the word |

### BNCC Computação, annex to Parecer CNE/CEB 2/2022: `extract_computing.py`

| Case | Decision |
|---|---|
| `(EF05CO011)` printed with three digits (PDF 36) | recognised as `EF05CO11`; the printed form is kept in `printed_code`. Beware of prefix searches: `EF05CO01` matches `EF05CO011` |
| One skill with two rows of explanation and examples on the right-hand page: EF15CO02 (PDF 39), EF15CO05 (PDF 41), EF07CO01 (PDF 47) | both stay, in order. No right-hand row may span more than one skill (the extractor fails) |
| Anos finais with five columns: object in two levels and a statement without a code that groups skills | fields for the object, the sub-object, the general statement and the skill text; the statement is repeated on every row it covers |
| EM competences: the list (PDF 65) and the table column print different texts for competences 4, 5 and 7 | both versions stay as printed; the competence number of each skill comes from the order (the k-th distinct cell of the table is competence k of the list) |
| "(cont.)" at the end of cells (EF09CO05, PDF 58) | kept; whoever groups by object strips the suffix before comparing |
| Checked hyphens: "vice-versa" (EF05CO03), "inglês-espanhol" (EF69CO10), "on-line" (EF06CO09, ambiguous in the document; kept as printed) | the hyphen belongs to the word |
| "responsabilidad" + "e" split without a hyphen (object of EF09CO06 to EF09CO09, PDF 58) | joined as "responsabilidade" |
| Axis printed in upper case and rotated | normalised to Pensamento Computacional, Mundo Digital or Cultura Digital; the printed form is kept in its own field; any other value makes the extractor fail |
| Identical texts across codes (e.g. EF03CO03 = EF15CO04; EF06CO02 to EF06CO08 = EF69CO02 to EF69CO08) and explanations repeated between the year table and the "por etapa" one | kept; the text is not a key |
| EF06CO01 ends without a full stop, at "'tipo de dados'" | as printed |
| Only age group 03 has objectives in EI | as printed. The age comes in `age_group` (`03`, from the code), the canonical property; `age_range` stays null, because the document does not print the range (the final version prints it and carries it in both fields). Nothing is filled in from a map |
| Organiser and object ids (slug of the text) | cut at a word boundary: the words that start within the first 60 characters stay whole (`.../enunciado-geral/entender-como-os-dados-sao-armazenados-processados-e-transmitidos`). Cutting before the word that crosses the limit would make "Segurança e responsabilidade no uso da tecnologia computacional" collide with another object. Rule for Computação only; the final version keeps the hard cut at 60 characters, already published |
| Outside the extraction | cover and pages without text (PDF 1, 2, 4), table of contents (PDF 3), separators (PDF 14, 64). Inside: every table and the lists of EI premises and of EF and EM competences |

### Normative acts: `extract_acts.py`

| Case | Decision |
|---|---|
| Source of each value | Declared table `ACTS` at the top of the extractor: file and page of each field (header, collegiate body, summary, gazette note, entry into force, grounding opinion; for an opinion, approval stamp, identification and ASSUNTO). The value comes from the page through a pattern; the pattern must match exactly once |
| Link act → framework | Declared table `LINKS`, with the page and the printed excerpt; the excerpt must be on the page and carry the verb of the relation (`institu`, `define normas`, `anexos`). The relation follows the verb of the act |
| Stages of Res. CNE/CP 2/2017 | Art. 4º applies the BNCC to Educação Básica; EI and EF come from the chapters "DA BNCC NA EDUCAÇÃO INFANTIL" and "DA BNCC NO ENSINO FUNDAMENTAL" (PDF 7; both printed as "CAPÍTULO IV") |
| Header of Res. CNE/CP 4/2018 without the collegiate body ("RESOLUÇÃO Nº 4") | The collegiate body comes from the line "CONSELHO PLENO" (PDF 1) |
| In force "na data de sua publicação" (Res. 2/2017, Res. 4/2018) | Derived: gazette date of the resolution itself |
| Date of the approval ordinance of Pareceres CNE/CP 15/2017 and 15/2018 | Only the resolution they ground prints it (PDF 1 of each); the ordinance number must match the stamp of the opinion |
| Approval by dispatch (Pareceres CNE/CEB 2/2022 and 4/2024) | The PDFs give only the gazette date of the dispatch; the date of the dispatch stays null |
| LexML URN | Resolutions only, by the rule `urn:lex:br:conselho.nacional.educacao;<collegiate body>:resolucao:<date>;<number>`. Opinions have no URN |
| Approval instrument | As printed on the stamp of the opinion: "Portaria n° 1.570", "Despacho do Ministro" |
