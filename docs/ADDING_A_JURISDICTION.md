# Adding a jurisdiction

The scanners, agents and renderer are jurisdiction-neutral. A jurisdiction is a folder of data under `skills/ph-privacy-audit/references/<j>/`, selected with `--jurisdiction <j>` (default `ph`). This guide uses `sg` (Singapore) as the example.

What a jurisdiction does **not** change: `references/common/` (data categories, code signals and the SDK catalog are shared), and the code in `scripts/` and `agents/` under `skills/ph-privacy-audit/`.

## 1. Collect the sources

1. Download each official text (statute, regulations, regulator guidance) from the official publisher only.
2. Record each one in `references/sg/SOURCES.md`, using the same columns as `references/ph/SOURCES.md`: instrument ID, title, date, Markdown path, anchor prefix, raw file name, page count, SHA-256 and official URL. Add a snapshot date. Reports print it.
3. Keep the originals in `sources/raw/`. That folder is git-ignored; the hashes in `SOURCES.md` let anyone check a copy.

## 2. Convert to sectioned Markdown

Each source becomes one Markdown file with an anchor before every section:

```markdown
<a id="sg-pdpa-sec-20"></a>

## Sec. 20

20.—(1) An organisation must ...
```

- The anchor format is `<anchor prefix>-sec-<n>`. Citations use the leading number of `section` (for example `"20(1)(a)"`) to check that they point at the right anchor.
- The text must be verbatim. Only page furniture (page numbers, running headers) may be dropped. Log everything you drop or move.

`tools/ingest_pdf.py` does this for the Philippine PDFs. Its `DOCS` list, furniture patterns and output paths are PH-specific (it writes to `skills/ph-privacy-audit/references/ph/`). For a new jurisdiction, add your documents and make the output folder a parameter. Keep its self-check, which asserts that no word was added, removed or changed. Note any text defects in `references/sg/PROOFREADING.md`, and avoid quoting near them.

## 3. Write `classification.yaml`

Map **every** category id in `references/common/data-categories.yaml` to a local classification. Use `references/ph/classification.yaml` as the model:

```yaml
jurisdiction: sg
bases:
  pd:
    instrument: SG-PDPA
    section: "2(1)"
    anchor: statutes/sg-pdpa.md#sg-pdpa-sec-2
    quote: "<verbatim text from the bundled file>"
classifications:
  - category: email
    classification: personal_information
    basis: [pd]
    status: approved
    review: "YYYY-MM-DD <who> plain-sense review; not reviewed by a lawyer"
```

`classification` is one of: `personal_information`, `sensitive_personal_information`, `ambiguous` or `not_personal_information`. Use `ambiguous` with a note when the law is unclear. If the law has no sensitive tier, say so in the notes and use `severity_as` to keep severities sensible.

## 4. Write `obligations.yaml`

Each obligation is one rule the checker evaluates. Copy the field layout from `references/ph/obligations.yaml`:

| Field | Purpose |
|---|---|
| `id` | Stable id, for example `SG-PDPA-NOTICE-001`. Never reuse or renumber an id. |
| `status`, `review` | Only `approved` entries are used. `review` records who checked the rule against the quoted text, and when. |
| `title`, `category` | `category` is one of the categories used in `ph` (`transparency`, `consent`, `security`, ...). Reuse them so reports group the same way. |
| `detectability` | `code`, `partial` or `organizational`. Organizational rules become questions, not findings. |
| `legal_basis` | One or more `{instrument, section, anchor, quote}`. Every quote is verified. |
| `applies_when`, `code_signals`, `evidence_required` | Tell the checker when the rule applies and what proof a finding needs. |
| `finding_template`, `severity_guide`, `suggested_fix`, `drafting_impact`, `notes` | Report wording, severity rules, the fix, what the notice must say, and caveats. |

Rules for authored text: never write `compliant`, `violat*`, `unlawful` and so on (see `scripts/verify_citations.py`). Quote only what the rule needs.

## 5. Privacy notice template

The drafter uses `skills/ph-privacy-audit/assets/privacy-notice-template.md`. That template's sections follow the Philippine notice items. For another jurisdiction, add a template for it and make the drafter pick the template by `J`. This is the one code change a new jurisdiction currently needs.

## 6. Check it

```sh
python3 skills/ph-privacy-audit/scripts/verify_citations.py --jurisdiction sg     # every quote, anchor and section
python3 skills/ph-privacy-audit/scripts/build_inventory.py evals/fixtures/fx-clean --out-dir /tmp/sg --jurisdiction sg
python3 -m unittest
```

- Add a test like `test_ph_classification_covers_every_category` in `tests/test_data_files.py` for the new jurisdiction.
- Add or reuse eval fixtures, with answer keys that name the new obligation ids.

## 7. Document it

- Add the jurisdiction to the README ("What it does not do" currently says Philippines only).
- State the review level plainly. Rules approved by a maintainer are not legal advice; say whether a lawyer has reviewed them.
