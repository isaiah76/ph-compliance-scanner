#!/usr/bin/env python3
"""Collect evidence about how an app asks for and records consent.

Usage: detect_consent_flow.py REPO [--out FILE]

Reports evidence only, each item with file:line. It does not decide
whether consent is valid; the checker agent compares the evidence with
the obligations. Sections:
  cmp              consent management platforms (from sdk-catalog.yaml)
  banner           custom cookie or consent banner code
  trackers         tracker SDK loads or init calls, with `gated` true when a
                   consent attribute or consent check is on or near the line
  pre_ticked       checked-by-default boxes or default=True consent fields
  choices          accept_all / reject / preferences controls
  purposes         separate consent purposes (data-category values, *_consent fields)
  withdrawal       ways to withdraw consent or opt out
  consent_records  code that stores when or what a person agreed to
  bundled          one control that mixes terms with marketing or sharing
  implied          "by using / signing up you agree" wording
Local only: reads files, makes no network calls.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (compile_required, is_test_path, iter_code_lines, read_lines,  # noqa: E402
                    snippet, walk, write_json)
from detect_sdks import Catalog, Detector  # noqa: E402

DOC_EXTS = {".md", ".mdx", ".txt"}
GATE_WINDOW = 8  # lines before a tracker init searched for a consent check
SCRIPT_SRC = re.compile(r'<script\b[^>]*\bsrc\s*=\s*["\x27]([^"\x27?#]+)', re.I)

PATTERNS = {
    "banner": [
        r'cookie[-_ ]?(banner|consent|notice|bar|popup|modal)',
        r'consent[-_ ]?(banner|modal|dialog|popup|bar)',
        r'\b(CookieBanner|ConsentBanner|CookieConsent|ConsentModal)\b',
    ],
    "accept_all": [r'accept[-_ ]?all|acceptAll|allow[-_ ]?all|allowAll'],
    "reject": [r'reject[-_ ]?all|rejectAll|\bdecline\b|deny[-_ ]?all|denyAll|(necessary|essential)[-_ ]?only|acceptNecessary'],
    "preferences": [r'manage[-_ ]?(preferences|cookies|consent|settings)|customi[sz]e|cookie[-_ ]?settings|preference[-_ ]?cent(er|re)|showPreferences'],
    "withdrawal": [
        r'withdraw[-_ ]?consent|revoke[-_ ]?consent|consent[-_ ]?(revoke|withdraw)|withdrawConsent|revokeConsent',
        r'Cookiebot\.renew|OneTrust\.ToggleInfoDisplay|CookieConsent\.showPreferences',
        r'setAnalyticsCollectionEnabled\(\s*false|opt_?out_?(tracking|capturing)|\boptOut\(|\.reset\(\)\s*;?\s*//\s*consent',
    ],
    "consent_records": [
        r'consent(ed)?_?(at|date|timestamp|time|version|given|record|log|ip|source)\b',
        r'\b(ConsentRecord|ConsentLog|UserConsent|consent_logs?|user_consents?)\b',
        r'\b(agreed|accepted)_?(at|on|date)\b|(terms|privacy|policy)_?(accepted|agreed)(_?(at|on|version))?\b',
    ],
    "implied": [
        r'by\s+(using|continuing|signing\s+up|registering|creating\s+an\s+account|clicking|accessing)[^"\x27<]{0,80}\b(you\s+)?(agree|consent|accept)',
    ],
}
CONSENT_GATE = compile_required([
    r'type\s*=\s*["\x27]text/plain["\x27]',
    r'data-(cookieconsent|category|cookiecategory|consent)\s*=',
    r'optanon-category-|class\s*=\s*["\x27][^"\x27]*cmplz',
    r'consent|OnetrustActiveGroups|Cookiebot\.consent|gdprApplies|tcfapi',
    r'\b(analytics|ad)_storage\b',
    r'opt_?in|optedIn|hasOptedIn',
    r'requestTrackingAuthorization|ATTrackingManager|ConsentInformation|UserMessagingPlatform|\bUMP\b',
    r'collection_?enabled|setAnalyticsCollectionEnabled\(\s*true|setDataCollectionEnabled',
])
CHECKBOX = compile_required([r'type\s*=\s*["\x27]checkbox["\x27]|\bCheckbox\b|\bCheckBox\b|\bSwitch\b|\bToggle\b'])
CHECKED = compile_required([r'\bchecked(\s*=\s*["\x27{]?\s*(true|checked)?)?(?=[\s/>}]|$)|defaultChecked|isChecked\s*=\s*true|android:checked\s*=\s*"true"'])
CONSENT_WORDS = compile_required([r'consent|agree|marketing|newsletter|subscribe|promo|offers|third[-_ ]?part|share|partners|personali[sz]|analytics|tracking'])
DEFAULT_TRUE = compile_required([
    r'(consent|marketing|newsletter|opt_?in|subscribe|promo|share|tracking)\w*\s*[:=].*default\s*[:=]\s*(True|true)',
    r'(consent|marketing|newsletter|opt_?in|subscribe|promo|share|tracking)\w*\s*[:=]\s*(useState\()?\s*(True|true)\b',
    r'(consent|marketing|newsletter|opt_?in|subscribe|promo|share|tracking)\w*\s+(BOOLEAN|BOOL|TINYINT|INTEGER|INT)\b.*\bDEFAULT\s+(TRUE|1)\b',
])
BUNDLED = compile_required([
    r'(agree|accept|consent)[^\n]{0,120}terms[^\n]{0,120}(marketing|newsletter|promotion|offers|third[-_ ]?part|partners|share)',
    r'(agree|accept|consent)[^\n]{0,120}(marketing|newsletter|promotion|offers|third[-_ ]?part|partners)[^\n]{0,120}terms',
])
PURPOSE_ATTR = re.compile(r'data-(?:cookieconsent|category|cookiecategory)\s*=\s*["\x27]!?([\w,\s-]+)["\x27]', re.I)
PURPOSE_FIELD = re.compile(r'\b((?:[a-z]+_)+consent|consent_(?:for_)?[a-z]+|[a-z]+_opt_?in)\b', re.I)
NOT_PURPOSE = re.compile(r'consent_(at|date|timestamp|time|version|given|record|log|ip|source|id|status|banner|modal|mode|manager|form|text)$', re.I)


class ConsentScanner:
    def __init__(self, catalog: Catalog | None = None) -> None:
        self.catalog = catalog or Catalog()
        self.res = {k: compile_required(v) for k, v in PATTERNS.items()}

    @staticmethod
    def item(rel: str, no: int, line: str, **extra: Any) -> dict[str, Any]:
        d = {"file": rel, "line": no, "snippet": snippet(line), "in_test": is_test_path(rel)}
        d.update(extra)
        return d

    @staticmethod
    def new_state() -> dict[str, Any]:
        out: dict[str, Any] = {k: [] for k in ("cmp", "banner", "trackers", "pre_ticked", "purposes",
                                               "withdrawal", "consent_records", "bundled", "implied")}
        out["choices"] = {"accept_all": [], "reject": [], "preferences": []}
        return out

    def scan(self, root: str | Path) -> dict[str, Any]:
        root = Path(root)
        out = self.new_state()
        detector = Detector(self.catalog)
        files: dict[str, list[str]] = {}
        for rel, path in walk(root):
            if Path(rel).suffix.lower() in DOC_EXTS:
                continue
            lines = read_lines(path)
            files[rel] = lines
            detector.scan_lines(rel, lines)
            self.scan_lines(rel, lines, out)
        return self.finalize(files, detector.hits, out)

    def finalize(self, files: dict[str, list[str]], detector_hits: list[dict[str, Any]],
                 out: dict[str, Any]) -> dict[str, Any]:
        # local scripts loaded only after consent: <script type="text/plain" data-category=... src="/js/x.js">
        gated_srcs: dict[str, dict[str, Any]] = {}
        for rel, lines in files.items():
            for no, line in enumerate(lines, 1):
                src, gate_m = SCRIPT_SRC.search(line), CONSENT_GATE.search(line)
                if src and gate_m and "://" not in src.group(1):
                    gated_srcs[src.group(1).lstrip("./")] = {"file": rel, "line": no, "match": gate_m.group(0)}

        for hit in detector_hits:
            if hit["file"] not in files:
                continue
            spec = self.catalog.sdks[hit["sdk"]]
            if spec["purpose"] == "cmp":
                out["cmp"].append(dict(hit))
            elif spec.get("tracker") and hit["via"] in ("script_host", "code"):
                lines = files.get(hit["file"], [])
                lo = max(0, hit["line"] - 1 - GATE_WINDOW)
                gate = None
                for i in range(hit["line"] - 1, lo - 1, -1):
                    m = CONSENT_GATE.search(lines[i]) if i < len(lines) else None
                    if m:
                        gate = {"file": hit["file"], "line": i + 1, "match": m.group(0)}
                        break
                if gate is None:
                    gate = next((g for src, g in gated_srcs.items() if hit["file"].endswith(src)), None)
                out["trackers"].append({
                    "sdk": hit["sdk"], "purpose": spec["purpose"], "file": hit["file"],
                    "line": hit["line"], "via": hit["via"], "snippet": hit["snippet"],
                    "gated": gate is not None, "gate": gate, "in_test": hit["in_test"],
                })

        out["summary"] = {
            "cmp_found": bool(out["cmp"]),
            "banner_found": bool(out["banner"]),
            "trackers": len(out["trackers"]),
            "trackers_ungated": sum(not t["gated"] for t in out["trackers"]),
            "has_reject_choice": bool(out["choices"]["reject"]),
            "has_preferences": bool(out["choices"]["preferences"]),
            "purposes": sorted({p["purpose"] for p in out["purposes"]}),
            "pre_ticked": len(out["pre_ticked"]),
            "withdrawal": len(out["withdrawal"]),
            "consent_records": len(out["consent_records"]),
            "bundled": len(out["bundled"]),
            "implied": len(out["implied"]),
        }
        return {"tool": "detect_consent_flow", "files_scanned": len(files), **out}

    def scan_lines(self, rel: str, lines: list[str], out: dict[str, Any]) -> None:
        for no, line in iter_code_lines(rel, lines):
            for key in ("banner", "withdrawal", "consent_records", "implied"):
                if self.res[key].search(line):
                    out[key].append(self.item(rel, no, line))
            for key in ("accept_all", "reject", "preferences"):
                if self.res[key].search(line):
                    out["choices"][key].append(self.item(rel, no, line))
            near = " ".join(lines[max(0, no - 3):no + 2])
            if CHECKBOX.search(near) and CHECKED.search(line) and CONSENT_WORDS.search(near):
                out["pre_ticked"].append(self.item(rel, no, line, kind="checked_box"))
            elif DEFAULT_TRUE.search(line):
                out["pre_ticked"].append(self.item(rel, no, line, kind="default_true"))
            if BUNDLED.search(line):
                out["bundled"].append(self.item(rel, no, line))
            for m in PURPOSE_ATTR.finditer(line):
                for name in m.group(1).split(","):
                    name = name.strip().lower()
                    if name and name != "ignore":
                        out["purposes"].append(self.item(rel, no, line, purpose=name))
            for m in PURPOSE_FIELD.finditer(line):
                name = m.group(1).lower()
                if not NOT_PURPOSE.search(name):
                    out["purposes"].append(self.item(rel, no, line, purpose=name))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if not Path(args.repo).is_dir():
        ap.error(f"not a directory: {args.repo}")
    write_json(ConsentScanner().scan(args.repo), args.out)


if __name__ == "__main__":
    main()
