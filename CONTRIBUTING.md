# Contributing

Thanks for helping. This project maps code to privacy law, so accuracy matters more than coverage. A missed gap is better than a wrong legal claim.

## Setup

You need Python 3.9 or newer. There is nothing to install: the scripts use the standard library only.

```sh
git clone https://github.com/isaiah76/ph-compliance-scanner-skill.git
cd ph-compliance-scanner-skill
python3 -m unittest                                           # tests, including the deterministic evals
python3 skills/ph-privacy-audit/scripts/verify_citations.py   # every legal quote and banned wording
```

Optional: `mypy --strict --python-version 3.10 skills/ph-privacy-audit/scripts`. The code is fully typed.

To try the whole skill in Claude Code, load this checkout as a plugin:

```sh
claude --plugin-dir /path/to/ph-compliance-scanner-skill
```

## Ways to help

- **Report false positives or misses.** Open an issue with a small, made-up snippet that shows the problem. Do not paste private code or real personal data.
- **Add an SDK** to `skills/ph-privacy-audit/references/common/sdk-catalog.yaml`. Use the exact package names from the registry (npm, PyPI, Maven). Take `region` and `data_categories` from the vendor's own docs and link them in `sources`. If the vendor does not state a region, write `"not stated"`.
- **Improve detection** in `skills/ph-privacy-audit/references/common/*.yaml` or `skills/ph-privacy-audit/scripts/`. Add a test that fails without your change.
- **Add an eval fixture** in `evals/fixtures/`, with its answer key in `evals/expected/`. See `evals/RUBRIC.md`. Fixture code must look like a normal app: no comments or names that hint at the planted gaps.
- **Correct an obligation or classification.** Cite the bundled section and quote the text that supports the change.
- **Add a jurisdiction.** See `docs/ADDING_A_JURISDICTION.md`.

## Rules

1. **No legal text from memory.** Every quote must be copied from a file under `skills/ph-privacy-audit/references/<jurisdiction>/`, and it must pass `verify_citations.py`. To add a new legal source, follow the conversion steps in `docs/ADDING_A_JURISDICTION.md`, and record its official URL and hash in `SOURCES.md`.
2. **No legal conclusions.** Do not write `compliant`, `non-compliant`, `violat*`, `illegal` or `unlawful` in rules, reports or agent prompts. Write "possible gap". The check skips quotes, code and paths.
3. **Evidence or question.** A finding must point to `file:line`. Anything code cannot show becomes a question for the organization.
4. **Local only.** No network calls and no third-party Python packages in `skills/ph-privacy-audit/scripts/`. Code must run on Python 3.9.
5. **Reviews are honest.** A rule's `review:` field says who checked it, and how. Do not mark a rule as lawyer-reviewed unless a lawyer reviewed it.

## Pull requests

- Keep each change focused, with a short, direct commit message.
- `python3 -m unittest` and `python3 skills/ph-privacy-audit/scripts/verify_citations.py` must pass.
- If fixture lines move, update the `file:line` locations in the matching answer key.
- You do not need to run the paid end-to-end evals (`evals/run_e2e.sh`). The maintainer runs them before releases.

By contributing, you agree that your contribution is licensed under the [Apache-2.0](LICENSE) license.
