#!/usr/bin/env python3
"""Detect third-party SDKs listed in references/common/sdk-catalog.yaml.

Usage: detect_sdks.py REPO [--out FILE]

Evidence sources, each reported with file:line:
  npm    package.json dependency sections
  pypi   requirements*.txt, pyproject.toml, Pipfile
  maven  build.gradle(.kts), libs.versions.toml, pom.xml
  script_host / code   script hosts and init-call patterns in any source file
Local only: reads files, makes no network calls.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import (compile_any, compile_required, is_test_path, iter_code_lines,  # noqa: E402
                    load_ref, read_lines, snippet, walk, write_json)

NPM_SECTIONS = ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies")
PY_NAME_RE = re.compile(r"""^\s*["']?([A-Za-z0-9][A-Za-z0-9._-]*)""")
PY_QUOTED_RE = re.compile(r"""["']([A-Za-z0-9][A-Za-z0-9._-]*)\s*(?:\[[^\]]*\])?\s*(?:[<>=!~;@ ]|["'])""")
GROUP_NAME_RE = re.compile(r"""group\s*=\s*["']([\w.-]+)["'].*?name\s*=\s*["']([\w.-]+)["']""")
POM_TAG_RE = re.compile(r"<(groupId|artifactId)>\s*([^<\s]+)\s*</")


def pep503(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def is_requirements(name: str) -> bool:
    return name.startswith("requirements") and name.endswith((".txt", ".in"))


class Catalog:
    def __init__(self, doc: dict[str, Any] | None = None) -> None:
        doc = doc or load_ref("common/sdk-catalog.yaml")
        self.sdks = {s["id"]: s for s in doc["sdks"]}
        self.npm, self.pypi, self.maven = {}, {}, {}
        for s in doc["sdks"]:
            pk = s.get("packages") or {}
            for n in pk.get("npm", []):
                self.npm[n] = s["id"]
            for n in pk.get("pypi", []):
                self.pypi[pep503(n)] = s["id"]
            for n in pk.get("maven", []):
                self.maven[n] = s["id"]
        self.hosts = [(s["id"], re.compile(r"(?<![\w.-])" + re.escape(h) + r"(?![\w-])", re.I))
                      for s in doc["sdks"] for h in s.get("script_hosts") or []]
        self.code = [(s["id"], compile_required(s["line_patterns"]))
                     for s in doc["sdks"] if s.get("line_patterns")]
        self.maven_re = compile_any(
            [re.escape(m) + r"(?=[:\"'@\s)]|$)" for m in self.maven], 0)


class Detector:
    def __init__(self, catalog: Catalog | None = None) -> None:
        self.cat = catalog or Catalog()
        self.hits: list[dict[str, Any]] = []

    def add(self, sdk: str, rel: str, no: int, via: str, match: str, line: str, dev: bool = False) -> None:
        self.hits.append({"sdk": sdk, "file": rel, "line": no, "via": via, "match": match,
                          "snippet": snippet(line), "dev": dev, "in_test": is_test_path(rel)})

    # -------------------------------------------------------------- manifests
    def package_json(self, rel: str, lines: list[str]) -> None:
        try:
            doc = json.loads("\n".join(lines))
        except ValueError:
            doc = {}
        for section in NPM_SECTIONS:
            deps = doc.get(section) if isinstance(doc, dict) else None
            for name in deps or {}:
                sdk = self.cat.npm.get(name)
                if not sdk:
                    continue
                key = re.compile(r'"' + re.escape(name) + r'"\s*:')
                no = next((i for i, l in enumerate(lines, 1) if key.search(l)), 1)
                self.add(sdk, rel, no, "npm", name, lines[no - 1], dev=section == "devDependencies")

    def python_deps(self, rel: str, lines: list[str], quoted: bool) -> None:
        for no, line in enumerate(lines, 1):
            if line.lstrip().startswith("#"):
                continue
            names = [m.group(1) for m in PY_QUOTED_RE.finditer(line)] if quoted else []
            m = PY_NAME_RE.match(line)
            if m:
                names.append(m.group(1))
            for name in names:
                sdk = self.cat.pypi.get(pep503(name))
                if sdk:
                    self.add(sdk, rel, no, "pypi", name, line)
                    break

    def gradle(self, rel: str, lines: list[str]) -> None:
        for no, line in enumerate(lines, 1):
            if line.lstrip().startswith("//"):
                continue
            m = self.cat.maven_re.search(line) if self.cat.maven_re else None
            coord = m.group(0) if m else None
            if not coord:
                g = GROUP_NAME_RE.search(line)
                if g and f"{g.group(1)}:{g.group(2)}" in self.cat.maven:
                    coord = f"{g.group(1)}:{g.group(2)}"
            if coord:
                self.add(self.cat.maven[coord], rel, no, "maven", coord, line)

    def pom(self, rel: str, lines: list[str]) -> None:
        group = None
        for no, line in enumerate(lines, 1):
            for tag, value in POM_TAG_RE.findall(line):
                if tag == "groupId":
                    group = value
                elif group:
                    coord = f"{group}:{value}"
                    if coord in self.cat.maven:
                        self.add(self.cat.maven[coord], rel, no, "maven", coord, line)
            if "</dependency>" in line or "</plugin>" in line:
                group = None

    # ----------------------------------------------------------- source files
    def source(self, rel: str, lines: list[str]) -> None:
        for no, line in iter_code_lines(rel, lines):
            seen = set()
            for sdk, rx in self.cat.hosts:
                if sdk not in seen:
                    m = rx.search(line)
                    if m:
                        seen.add(sdk)
                        self.add(sdk, rel, no, "script_host", m.group(0), line)
            for sdk, rx in self.cat.code:
                if sdk not in seen:
                    m = rx.search(line)
                    if m:
                        seen.add(sdk)
                        self.add(sdk, rel, no, "code", m.group(0)[:80], line)

    def scan_lines(self, rel: str, lines: list[str]) -> None:
        name = Path(rel).name
        if name == "package.json":
            self.package_json(rel, lines)
        elif is_requirements(name):
            self.python_deps(rel, lines, quoted=False)
        elif name in ("pyproject.toml", "Pipfile"):
            self.python_deps(rel, lines, quoted=True)
        elif name.endswith((".gradle", ".gradle.kts")) or name == "libs.versions.toml":
            self.gradle(rel, lines)
        elif name == "pom.xml":
            self.pom(rel, lines)
        else:
            self.source(rel, lines)

    def scan_file(self, rel: str, path: Path) -> None:
        self.scan_lines(rel, read_lines(path))

    def result(self, files_scanned: int) -> dict[str, Any]:
        found: dict[str, list[dict[str, Any]]] = {}
        for h in self.hits:
            found.setdefault(h["sdk"], []).append({k: v for k, v in h.items() if k != "sdk"})
        keys = ("name", "vendor", "purpose", "tracker", "data_categories", "region", "sources", "notes")
        sdks = []
        for sid, evidence in found.items():
            spec = self.cat.sdks[sid]
            entry: dict[str, Any] = {"id": sid}
            entry.update({k: spec[k] for k in keys if k in spec})
            entry["dev_only"] = all(e["dev"] for e in evidence)
            entry["evidence"] = evidence
            sdks.append(entry)
        sdks.sort(key=lambda s: s["id"])
        return {"tool": "detect_sdks", "files_scanned": files_scanned, "sdks": sdks}

    def scan(self, root: str | Path) -> dict[str, Any]:
        files = 0
        for rel, path in walk(root):
            files += 1
            self.scan_file(rel, path)
        return self.result(files)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if not Path(args.repo).is_dir():
        ap.error(f"not a directory: {args.repo}")
    write_json(Detector().scan(args.repo), args.out)


if __name__ == "__main__":
    main()
