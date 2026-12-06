# Proofreading list

These passages need checking against the original PDFs in `sources/raw/`. Nothing listed here was corrected in the Markdown. Line numbers refer to the Markdown files as generated on 2026-12-05.

Status key: `[ ]` open · `[x]` checked by user.

## 1. Text differences between IRR-2016 and IRR-AMENDED with no amendment note

A word-level diff of every section found these differences. Changes marked "as amended" or "superseded" in IRR-AMENDED are left out (Sec. 3(f), Sec. 20). So are footnote markers, heading case and quote style.

- [x] **Sec. 3(j) "Personal data".**
  - IRR-2016 (`irr-ra-10173-2016.md:305`): "“Personal data” refers to all types of personal information;"
  - IRR-AMENDED (`irr-ra-10173-as-amended.md:293`): "“Personal data” refers to all types of personal information and sensitive personal information;"
  - No amendment note is given. Resolved: rely on IRR-AMENDED. Sensitive personal information is defined as a kind of personal information (RA-10173 Sec. 3(l); IRR Sec. 3(t)), so the two wordings have the same scope.
- [x] **Sec. 5 (typo, fixed in IRR-AMENDED).** IRR-2016 line 468 reads "including the the name"; IRR-AMENDED line 425 reads "including the name".
- [x] **Sec. 34 (typo, fixed in IRR-AMENDED).** IRR-2016 line 1721 reads "receipients"; IRR-AMENDED line 1424 reads "recipients".

## 2. Tables

- [ ] **NPC-CIRC-16-03, annex "Summary"** (`npc-circular-16-03.md`, anchor `npc-circ-16-03-annex`). The two-column table's cells are interleaved line by line, e.g. "When should notification of Within 72 hours from knowledge …". It is marked "do not cite"; cite Secs. 11–25 instead. Check against PDF page 11 if the summary is ever needed.

## 3. Footnotes

The converter moved page-bottom footnotes to `## Footnotes` at the end of each file. Check that each footnote starts and ends in the right place.

- [ ] IRR-AMENDED: 26 footnotes (PDF pages 3, 8, 9, 12, 15–19, 21–25).
- [ ] NPC-CIRC-2023-04: 20 extracted, numbered 1–21. In the PDF text layer, footnote 16 is fused onto footnote 15: "15 JVA v. UXXX, NPC Case No 19-498, at 8. 16Id." Check it on PDF page 9.
- [x] NPC-CIRC-2023-04 footnote 21 continues onto PDF page 12 as 5 unnumbered lines. The converter now moves them to the footnote (setting `fn_cont={12: 5}`). They had leaked into the body of Sec. 18.
- [ ] NPC-CIRC-2023-06: 3 footnotes (vendor web references on USB/device control).
- [ ] NPC-ADV-2023-01: 1 footnote. NPC-ADV-2024-03: 20 footnotes.
- [ ] URLs that wrap across lines in footnotes now contain a space, e.g. "https://www.privacy.gov.ph/wp- content/…" (NPC-CIRC-2023-04 footnotes 4, 7, 8, 11). Footnotes are not cited, so this is cosmetic.

## 4. Footnote markers fused to body words

Superscript markers come out of the PDF as digits attached to the preceding word. A citation quote must not include the fused word: `verify_citations.py` will not strip these digits.

- [ ] IRR-AMENDED: `sharing”1`, `);2`, `Act;4`, `individuals.5`, `Investigations.6`, `orders,8`, `data,9`, `Court;10`, `fees;11`, `security.14`, `sharing;15`, `agreement18`, `subjects,23`, `occasional,24`, `agency;26`. Rule headings also carry markers (e.g. "RULE VIII RIGHTS OF DATA SUBJECTS19").
- [ ] NPC-CIRC-2023-04: markers 1–21 (e.g. `vague4`, `notice.5`, `given.8`).
- [ ] NPC-CIRC-2023-06: `connected1;`, `solutions;2`, `ports.3`.
- [ ] NPC-ADV-2023-01: `application;1`.
- [ ] NPC-ADV-2024-03: `condition;1`, `information;2`, `child”3`, `capacities”4`, … `PIPs.20`.

## 5. Signature blocks

- [ ] Signature blocks with two side-by-side signatories run together on one line, e.g. "(Sgd.) IVY D. PATDU (Sgd.)DAMIAN DOMINGO O. MAPA" (IRR-AMENDED, NPC-CIRC-16-03, and all NPC circulars and advisories). These lines are not operative text.

## 6. Layout and paragraphing (cosmetic)

- [ ] Paragraph breaks are inferred from line length and list markers. A paragraph may be split or merged where the PDF layout was unusual. Line text is unchanged.
- [ ] All-caps titles are split into one paragraph per line (e.g. the RA 10173 long title).
- [ ] Markdown viewers renumber ordered lists. The raw `.md` text keeps the PDF numbering, and the raw text is authoritative.
- [ ] Hyphens at line ends are real hyphens, not word splits: "non-", "re-", "age-", "child-", "On-", "decision-", "web-", "straight-", "17-" + "01". Quotes across a line break must keep the hyphen.
- [ ] The NPC letterhead on page 1 (address, contact lines) is kept in the preamble of the NPC issuances.

## 7. Apparent OCR-type errors in the RA 10173 source

The NPC-hosted RA PDF has embedded fonts and is not a scan, so `pdftotext` extracts its text exactly. The typeset text itself contains these misreadings, probably carried over from an earlier digitization. Quotes for citations must avoid them, or cite the parallel IRR provision instead.

- [ ] `ra-10173.md:132` Sec. 3(l)(3): "cm-rent" (probably "current").
- [ ] `ra-10173.md:252` Sec. 7: "winch" (probably "which").
- [ ] `ra-10173.md:295` Sec. 7 and `:423` Sec. 11(f): "further,That" (missing space).
- [ ] `ra-10173.md:422` Sec. 11(f): "lie processed" (probably "be processed").
- [ ] `ra-10173.md:595` Sec. 16(d): "shall he informed" (probably "be").
- [ ] `ra-10173.md:939` Sec. 32 and `:994` Sec. 34: "shall he" (probably "be").
- [ ] `ra-10173.md:972` Sec. 36: "lie or she" (probably "he or she").
- [ ] The RA text has not been compared with the Official Gazette text. Other OCR errors may remain: these were found only by a scan for words that occur once in the corpus.
- [x] NPC-CIRC-16-03 Sec. 13: "particulary" appears as printed in the source (a typo in the original, not OCR).
