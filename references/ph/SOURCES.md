# Philippine legal sources

**Snapshot date: 2026-12-05.** All files were retrieved manually on this date from the official URLs below. Reports cite this date as the legal source snapshot.

Originals are kept in `sources/raw/` (not committed). Verify a local copy with `sha256sum sources/raw/*`.

## Conversion method

`tools/ingest_pdf.py` (poppler `pdftotext -layout` 26.11.0) converts each PDF text layer to Markdown. No OCR was needed: every file has a text layer.

- Legal text is kept verbatim. Runs of layout spaces are collapsed to one space. Line breaks inside a paragraph are kept as in the PDF.
- Page numbers, letterhead footers and running headers are dropped. Each dropped line is listed in `INGESTION_LOG.md`.
- Page-bottom footnotes move to a `## Footnotes` section at the end of each file. Footnote markers stay in the body as digits attached to the preceding word (e.g. `agreement18`).
- Before each section, the converter adds an anchor `<a id="<instrument>-sec-<n>"></a>` and a heading `## Sec. <n>`. Text before Section 1 goes under `<instrument>-preamble`. Headings, anchors and `<!-- -->` comments are not legal text.
- A self-check in the converter asserts that the body's word sequence equals the PDF's word sequence, minus the dropped page furniture and the moved footnotes.

Known conversion issues are listed in `PROOFREADING.md`.

## Instruments

| Instrument ID | Title | Date (from document) | Markdown | Anchor prefix |
|---|---|---|---|---|
| RA-10173 | Data Privacy Act of 2012 | Approved 15 Aug 2012 | `statutes/ra-10173.md` | `ra-10173` |
| IRR-2016 | Implementing Rules and Regulations of RA 10173 (Official Gazette publication) | Promulgated 24 Aug 2016 | `regulations/irr-ra-10173-2016.md` | `irr-2016` |
| IRR-AMENDED | Implementing Rules and Regulations of RA 10173, as amended (NPC consolidated copy) | Promulgated 24 Aug 2016; consolidation date not stated | `regulations/irr-ra-10173-as-amended.md` | `irr-amended` |
| NPC-CIRC-16-03 | Personal Data Breach Management | 15 Dec 2016 | `regulations/npc-circular-16-03.md` | `npc-circ-16-03` |
| NPC-CIRC-2020-03 | Data Sharing Agreements | 23 Dec 2020 | `regulations/npc-circular-2020-03.md` | `npc-circ-2020-03` |
| NPC-CIRC-2022-04 | Registration of Personal Data Processing System, Notification Regarding Automated Decision-Making or Profiling, Designation of Data Protection Officer, and the National Privacy Commission Seal of Registration | 05 Dec 2022 | `regulations/npc-circular-2022-04.md` | `npc-circ-2022-04` |
| NPC-CIRC-2023-04 | Guidelines on Consent | 07 Nov 2023 | `regulations/npc-circular-2023-04.md` | `npc-circ-2023-04` |
| NPC-CIRC-2023-06 | Security of Personal Data in the Government and the Private Sector | 01 Dec 2023 | `regulations/npc-circular-2023-06.md` | `npc-circ-2023-06` |
| NPC-ADV-2023-01 | Guidelines on Deceptive Design Patterns | 07 Nov 2023 | `advisories/npc-advisory-2023-01.md` | `npc-adv-2023-01` |
| NPC-ADV-2024-03 | Guidelines on Child-Oriented Transparency | 17 Dec 2024 | `advisories/npc-advisory-2024-03.md` | `npc-adv-2024-03` |
| NPC-ADV-2025-01 | Clarification on Certain Provisions of NPC Circular No. 2020-03 | 26 Jun 2025 | `advisories/npc-advisory-2025-01.md` | `npc-adv-2025-01` |

## Provenance

| Instrument ID | Raw file (`sources/raw/`) | Pages | SHA-256 | Official URL |
|---|---|---|---|---|
| RA-10173 | `DPA-of-2012_1.pdf` | 26 | `8e7c4e38fd1b3c3d38dd76dacef5074e77ce45410f0732d6c135a1d313a92033` | https://privacy.gov.ph/wp-content/uploads/2024/06/DPA-of-2012_1.pdf |
| IRR-2016 | `20160825-IRR-RA-10173-data-privacy.pdf` | 49 | `205acdc4d2620602fb49dd3bc582ec5e8f15a0775a81c8abc6620aadbf4af4cb` | https://www.officialgazette.gov.ph/images/uploads/20160825-IRR-RA-10173-data-privacy.pdf |
| IRR-AMENDED | `IRR_RA-10173-as-amended.pdf` | 29 | `1d8218f48661ea7fade72a3dda44de5a1cfc08cac50f857d5eb4248b5a45133d` | https://privacy.gov.ph/wp-content/uploads/2023/06/IRR_RA-10173-as-amended.pdf |
| NPC-CIRC-16-03 | `sgd-npc-circular-16-03-personal-data-breach-management.pdf` | 11 | `167c9177cbffb84149d689625b95ff0fd5fa00cc47292e74c7d49709ba066103` | https://privacy.gov.ph/wp-content/uploads/2022/01/sgd-npc-circular-16-03-personal-data-breach-management.pdf |
| NPC-CIRC-2020-03 | `Circular-Data-Sharing-Agreement-amending-16-02-21-Dec-2020-clean-copy-FINAL-LYA-and-JDN-signed-minor-edit.pdf` | 9 | `bf1c08d0b724a0a48213247f20371434262bc5535738845fdd88db473ced85ce` | https://privacy.gov.ph/wp-content/uploads/2021/01/Circular-Data-Sharing-Agreement-amending-16-02-21-Dec-2020-clean-copy-FINAL-LYA-and-JDN-signed-minor-edit.pdf |
| NPC-CIRC-2022-04 | `Circular-2022-04-1.pdf` | 16 | `ed55fe1814ff53c01d65a00581f4424271b778fa4b144ca66b63a13d6d14a36e` | https://privacy.gov.ph/wp-content/uploads/2023/05/Circular-2022-04-1.pdf |
| NPC-CIRC-2023-04 | `NPC-Circular-No.-2023-04_Guidelines-on-Consent_07Nov2023.pdf` | 14 | `260acf8ed16bc30cbd0e3c01569d163141615a7ee58233e78dd2f39b87a07286` | https://privacy.gov.ph/wp-content/uploads/2023/11/NPC-Circular-No.-2023-04_Guidelines-on-Consent_07Nov2023.pdf |
| NPC-CIRC-2023-06 | `NPC-Circular-Repeal-16-01-Signed.pdf` | 10 | `d717c2a447765723f004b48abcafeb0dc0376b8c7d44e90fd16021bc1bc6c4bc` | https://privacy.gov.ph/wp-content/uploads/2024/03/NPC-Circular-Repeal-16-01-Signed.pdf |
| NPC-ADV-2023-01 | `NPC-Advisory-No.-2023-01-Guidelines-on-Deceptive-Design-Patterns_7Nov23.pdf` | 4 | `f8849eaa6148de1dc5cfef25931cef50851b651e4960df16acb48f3a396e64f2` | https://privacy.gov.ph/wp-content/uploads/2023/11/NPC-Advisory-No.-2023-01-Guidelines-on-Deceptive-Design-Patterns_7Nov23.pdf |
| NPC-ADV-2024-03 | `Advisory-2024.12.17-Guidelines-on-Child-Oriented-Transparency-w-SGD.pdf` | 6 | `6e7927672808ba52d9bd368a8bf62d02ae39fcadfabf73b8ee6e65628067398c` | https://privacy.gov.ph/wp-content/uploads/2024/12/Advisory-2024.12.17-Guidelines-on-Child-Oriented-Transparency-w-SGD.pdf |
| NPC-ADV-2025-01 | `SGD-2025-01-DSA-Clarification.pdf` | 2 | `df401d9040fc913c627b62fe305b4cc272d4129144bd8a57e4f8169bab4a5841` | https://privacy.gov.ph/wp-content/uploads/2025/07/SGD-2025-01-DSA-Clarification.pdf |

## Known amendments and relationships

Recorded only from the text of the bundled files. Amendments by instruments that are not bundled are not tracked.

- **RA-10173:** none identified in the bundled sources.
- **IRR-2016:**
  - IRR-AMENDED marks Sec. 3(f) "as amended by NPC Circular No. 2020-03".
  - IRR-AMENDED states that "The entire Section 20 is superseded by NPC Circular No. 2020-03".
  - NPC-CIRC-2020-03 Sec. 20 says IRR provisions inconsistent with it "are deemed repealed or modified accordingly".
  - NPC-CIRC-2022-04 Sec. 40 says the same for registration.
- **IRR-AMENDED:** an NPC consolidation of IRR-2016. Its text differs from IRR-2016 in places that carry no amendment note (see `PROOFREADING.md` §1). Its footnotes refer to other NPC circulars, but footnotes are not operative text.
- **NPC-CIRC-16-03:** no amendment in the bundled sources. NPC-CIRC-2023-06 Sec. 33 refers to "the NPC's issuance on breach management" without naming it.
- **NPC-CIRC-2020-03:** Sec. 20 supersedes NPC Circular No. 16-02 (not bundled). NPC-ADV-2025-01 clarifies certain provisions.
- **NPC-CIRC-2022-04:** Sec. 40 supersedes NPC Circular No. 17-01 (not bundled).
- **NPC-CIRC-2023-04:** Sec. 26 is a general repealing clause; no instrument is named.
- **NPC-CIRC-2023-06:** Sec. 39 expressly repeals NPC Circular No. 16-01 (not bundled).

## Notes

- The RA 10173 copy is NPC-hosted. It has not been cross-checked against the Official Gazette text.
- Citation default (user decision, 2026-12-06): cite **IRR-AMENDED** for IRR provisions. IRR-2016 is kept for traceability only.
- Sec. 3(j) "Personal data": rely on the IRR-AMENDED wording. The two readings coincide, because RA-10173 Sec. 3(l) and both IRRs at Sec. 3(t) define sensitive personal information as "personal information: …". The IRR-2016 phrase "all types of personal information" therefore already covers it. See `PROOFREADING.md` §1.
