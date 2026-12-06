#!/usr/bin/env python3
"""Convert bundled legal-source PDFs in sources/raw/ to sectioned Markdown.

Dev-only tool (not shipped with the skill). Requires poppler's `pdftotext`.

The legal text is never rewritten. The converter only:
  * drops page furniture (page numbers, letterhead footers, running headers),
  * moves page-bottom footnotes to a "Footnotes" section at the end,
  * inserts blank lines between paragraphs and a synthetic anchor + heading
    before each section.
A self-check asserts that the word stream of the output body equals the word
stream of the input minus the dropped furniture, so no word is added, removed
or changed. Everything dropped or moved is written to a proofreading log.

Usage: python3 tools/ingest_pdf.py [repo_root]
"""
from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

FOOTER_COMMON = [
    r"^\d{1,3}$",                                   # page number
    r"^URL: https?:?//www\.privacy\.gov\.ph .*",     # NPC letterhead
    r"^\d+(st|nd|rd|th) Floor, .*",                  # NPC address
    r"^\d+th-\d+th Floors, .*",
    r"^Ref No\.: [A-Z]+-\d{2}-\d+( NPC_.*)?$",
    r"^NPC_[A-Z_]+-?V\d\.\d, ?R\d\.\d, ?\d{1,2} \w+ \d{4}$",
    r"^IRR OF RA 10173 Page \d+ of \d+$",
]


@dataclass
class Doc:
    slug: str
    raw: str
    out: str
    title: str
    furniture: list[str] = field(default_factory=list)  # extra page-edge patterns
    annex: str | None = None  # exact line that starts a trailing annex/table
    fn_cont: dict[int, int] = field(default_factory=dict)  # page -> bottom lines continuing previous footnote


DOCS = [
    Doc("ra-10173", "DPA-of-2012_1.pdf", "statutes/ra-10173.md",
        "Republic Act No. 10173 — Data Privacy Act of 2012"),
    Doc("irr-2016", "20160825-IRR-RA-10173-data-privacy.pdf",
        "regulations/irr-ra-10173-2016.md",
        "Implementing Rules and Regulations of RA 10173 (2016, as published in the Official Gazette)"),
    Doc("irr-amended", "IRR_RA-10173-as-amended.pdf",
        "regulations/irr-ra-10173-as-amended.md",
        "Implementing Rules and Regulations of RA 10173, as amended (NPC copy)"),
    Doc("npc-circ-16-03", "sgd-npc-circular-16-03-personal-data-breach-management.pdf",
        "regulations/npc-circular-16-03.md",
        "NPC Circular No. 16-03 — Personal Data Breach Management",
        [r"^NPC Circular No\. 2016-03$", r"^Personal Data Breach Management$",
         r"^15 December 2016$"], annex="Summary"),
    Doc("npc-circ-2020-03",
        "Circular-Data-Sharing-Agreement-amending-16-02-21-Dec-2020-clean-copy-FINAL-LYA-and-JDN-signed-minor-edit.pdf",
        "regulations/npc-circular-2020-03.md",
        "NPC Circular No. 2020-03 — Data Sharing Agreements"),
    Doc("npc-circ-2022-04", "Circular-2022-04-1.pdf", "regulations/npc-circular-2022-04.md",
        "NPC Circular No. 2022-04 — Registration of Personal Data Processing Systems and DPOs"),
    Doc("npc-circ-2023-04", "NPC-Circular-No.-2023-04_Guidelines-on-Consent_07Nov2023.pdf",
        "regulations/npc-circular-2023-04.md",
        "NPC Circular No. 2023-04 — Guidelines on Consent", fn_cont={12: 5}),
    Doc("npc-circ-2023-06", "NPC-Circular-Repeal-16-01-Signed.pdf",
        "regulations/npc-circular-2023-06.md",
        "NPC Circular No. 2023-06 — Security of Personal Data in the Government and the Private Sector"),
    Doc("npc-adv-2023-01",
        "NPC-Advisory-No.-2023-01-Guidelines-on-Deceptive-Design-Patterns_7Nov23.pdf",
        "advisories/npc-advisory-2023-01.md",
        "NPC Advisory No. 2023-01 — Guidelines on Deceptive Design Patterns"),
    Doc("npc-adv-2024-03",
        "Advisory-2024.12.17-Guidelines-on-Child-Oriented-Transparency-w-SGD.pdf",
        "advisories/npc-advisory-2024-03.md",
        "NPC Advisory No. 2024-03 — Guidelines on Child-Oriented Transparency"),
    Doc("npc-adv-2025-01", "SGD-2025-01-DSA-Clarification.pdf",
        "advisories/npc-advisory-2025-01.md",
        "NPC Advisory No. 2025-01 — Clarification on Data Sharing Agreements"),
]

SECTION_RE = re.compile(r"^(?:SECTION|SEC\.?|Section)\s+(\d+)\.")
BLOCK_START_RE = re.compile(
    r"^(?:SECTION|SEC\.?|Section)\s+\d+\."      # section
    r"|^(?:RULE|Rule|CHAPTER|Chapter|ARTICLE|PART)\b"
    r"|^\(?(?:[1-9]\d{0,2}|[a-zA-Z]|[ivxlcdm]{1,5})[.)](?:\s|$)"  # list markers: (a) 1. A. iv)
    r"|^WHEREAS\b|^NOW,? THEREFORE\b|^Approved"
)
MARKER_ONLY_RE = re.compile(r"^\(?(?:[1-9]\d{0,2}|[a-zA-Z]|[ivxlcdm]{1,5})[.)]$")
FOOTNOTE_RE = re.compile(r"^(\d{1,3})(?:\s+[A-Z“\"(].*)?$")  # "7 For ..." or bare "7"


def words(lines: list[str]) -> list[str]:
    return " ".join(lines).split()


def pdf_pages(path: Path) -> list[list[str]]:
    # -layout keeps list markers and headings on the same line as their text;
    # runs of layout spaces are collapsed to one (word content unchanged).
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], check=True,
                          capture_output=True, text=True).stdout
    pages = text.split("\f")
    if pages and not pages[-1].strip():
        pages.pop()
    return [[" ".join(ln.split()) for ln in p.splitlines() if ln.strip()] for p in pages]


def strip_furniture(pages, patterns, log):
    """Remove matching lines from the top/bottom 4 lines of each page (not page 1 top)."""
    regs = [re.compile(p) for p in patterns]
    out = []
    for i, lines in enumerate(pages, 1):
        keep = list(lines)
        for edge in ("top", "bottom"):
            if edge == "top" and i == 1:
                continue
            for _ in range(4):
                if not keep:
                    break
                idx = 0 if edge == "top" else -1
                if any(r.match(keep[idx]) for r in regs):
                    log.append(f"p{i} {edge}: dropped `{keep[idx]}`")
                    keep.pop(idx)
                else:
                    break
        out.append(keep)
    return out


def split_footnotes(pages, log, fn_cont):
    """Pull page-bottom footnote blocks whose numbers continue the doc's footnote sequence."""
    expected, notes, body = 1, [], []
    for i, lines in enumerate(pages, 1):
        if i in fn_cont:  # unnumbered tail of the previous page's last footnote
            k = len(lines) - fn_cont[i]
            notes[-1].extend(lines[k:])
            log.append(f"p{i}: moved {fn_cont[i]} line(s) continuing footnote to Footnotes")
            lines = lines[:k]
        # earliest line in the page's last 25 that starts the next expected footnote
        cut = next((j for j in range(max(0, len(lines) - 25), len(lines))
                    if (m := FOOTNOTE_RE.match(lines[j])) and expected <= int(m.group(1)) <= expected + 5
                    and not any(SECTION_RE.match(ln) for ln in lines[j:])), None)
        if cut is None:
            body.append(lines)
            continue
        block, cur = lines[cut:], None
        for ln in block:
            mm = FOOTNOTE_RE.match(ln)
            if mm and expected <= int(mm.group(1)) <= expected + 5:
                if int(mm.group(1)) != expected:
                    log.append(f"WARNING p{i}: footnote {mm.group(1)} found, expected {expected}")
                cur = [ln]
                notes.append(cur)
                expected = int(mm.group(1)) + 1
            else:
                cur.append(ln)
        log.append(f"p{i}: moved footnote(s) {block[0].split()[0]}–{expected - 1} to Footnotes")
        body.append(lines[:cut])
    return body, [" ".join(n) for n in notes]


def paragraphs(lines: list[str]) -> list[list[str]]:
    """Group lines into paragraphs; text of each line is kept verbatim."""
    widths = sorted(len(ln) for ln in lines) or [80]
    full = widths[int(len(widths) * 0.8)]
    paras: list[list[str]] = []
    pending_marker = None
    prev = ""
    for ln in lines:
        new = not prev.endswith("-") and (
               not paras or BLOCK_START_RE.match(ln) or ln.isupper()
               or prev.isupper()
               or (prev.endswith((".", ";", ":")) and len(prev) < 0.75 * full))
        if pending_marker is not None:
            paras[-1].append(ln)          # marker line + its text stay together
            pending_marker = None
        elif new:
            paras.append([ln])
        else:
            paras[-1].append(ln)
        if MARKER_ONLY_RE.match(ln):
            pending_marker = ln
        prev = ln
    return paras


def convert(doc: Doc, raw_dir: Path) -> tuple[str, list[str]]:
    log: list[str] = []
    pages = pdf_pages(raw_dir / doc.raw)
    pages = strip_furniture(pages, FOOTER_COMMON + doc.furniture, log)
    body_pages, notes = split_footnotes(pages, log, doc.fn_cont)
    lines = [ln for p in body_pages for ln in p]

    out = [f"# {doc.title}", "",
           f"<!-- Source: sources/raw/{doc.raw} — converted by tools/ingest_pdf.py. "
           "Legal text is verbatim from the PDF text layer; headings and anchors are added. -->",
           "", f'<a id="{doc.slug}-preamble"></a>', "", "## Preamble", ""]
    seen: list[int] = []
    paras = paragraphs(lines)
    if doc.annex:  # split the paragraph holding the annex start line
        i = next(i for i, p in enumerate(paras) if doc.annex in p)
        k = paras[i].index(doc.annex)
        paras[i:i + 1] = [p for p in (paras[i][:k], paras[i][k:]) if p]
    for para in paras:
        if doc.annex and para[0] == doc.annex:
            out += [f'<a id="{doc.slug}-annex"></a>', "", f"## Annex — {doc.annex}", "",
                    "<!-- Table in the PDF: columns are interleaved line by line in this "
                    "conversion. Do not cite; cite the numbered sections instead. -->", ""]
        m = SECTION_RE.match(para[0])
        if m:
            num = int(m.group(1))
            if num in seen:
                log.append(f"WARNING: duplicate section number {num}: `{para[0][:80]}`")
            elif seen and num != seen[-1] + 1:
                log.append(f"WARNING: section {num} follows {seen[-1]}: `{para[0][:80]}`")
            seen.append(num)
            out += [f'<a id="{doc.slug}-sec-{num}"></a>', "", f"## Sec. {num}", ""]
        out += para + [""]
    if notes:
        out += [f'<a id="{doc.slug}-footnotes"></a>', "", "## Footnotes", ""]
        for n in notes:
            out += [n, ""]

    # Self-check: body words unchanged and in order; footnote words unchanged.
    synthetic = re.compile(r'^(#|<a id=|<!--)')
    body_out = out[: out.index("## Footnotes") - 2] if notes else out
    assert words([l for l in body_out if not synthetic.match(l)]) == words(lines), doc.slug
    assert len(words(lines)) + len(words(notes)) == len(words([ln for p in pages for ln in p])), doc.slug
    log.append(f"sections: {len(seen)} ({seen[0] if seen else '-'}–{seen[-1] if seen else '-'}), "
               f"footnotes: {len(notes)}")
    return "\n".join(out).rstrip() + "\n", log


def main(root: Path) -> None:
    raw_dir, ref_dir = root / "sources/raw", root / "skills/ph-privacy-audit/references/ph"
    report = ["# Ingestion log", ""]
    for doc in DOCS:
        md, log = convert(doc, raw_dir)
        dest = ref_dir / doc.out
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(md, encoding="utf-8")
        report += [f"## {doc.slug} → skills/ph-privacy-audit/references/ph/{doc.out}", ""] + [f"- {l}" for l in log] + [""]
        print(f"{doc.slug}: {log[-1]}")
    (ref_dir / "INGESTION_LOG.md").write_text("\n".join(report), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve())
