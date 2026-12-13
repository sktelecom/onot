# Contributing to onot

Thanks for your interest in contributing! onot is an open source project jointly
developed by Kakao and SK telecom. This guide explains how to set up your
environment and get a change merged.

By participating, you agree to abide by our [Code of Conduct](CODE_OF_CONDUCT.md).

## Project layout

onot is a Python core with a React UI packaged as an installable desktop app.

- `src/onot/` — Python core (parsing, license resolution, rendering, CLI, local API)
- `frontend/` — React + Vite UI (Vitest tests)
- `electron/` — Electron desktop shell (Playwright E2E)
- `tests/` — Python test suite
- `docs/` — user guide, design notes (`DESIGN.md`), and decision records (`docs/2.0/`)

## Development setup

You need Python 3.11 or later, Node.js 24 and pnpm 10, which is what CI uses. Packaging
the desktop app also needs PyInstaller (CI pins `pyinstaller==6.20.0`).

### Python core

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[spdx,cyclonedx,excel,api,pdf,dev]"
```

### Frontend & desktop

```bash
pnpm -C frontend install
pnpm -C electron install
```

## Running checks

Before opening a pull request, run the full quality gate:

```bash
bash scripts/gate.sh   # English-only check, ruff, mypy, pytest (coverage ≥ 90), frontend, electron
```

Or run pieces individually:

```bash
python scripts/check_no_hangul.py                       # English-only guard
python scripts/check_changelog.py                       # CHANGELOG has the current version
ruff check src tests && ruff format --check src tests   # lint/format
mypy                                                    # types
pytest --cov=onot --cov-fail-under=90                   # Python tests
pnpm -C frontend test                                   # UI unit tests
pnpm -C electron test                                   # sidecar lifecycle tests
pnpm -C electron e2e                                    # Playwright against the app
```

CI runs the same checks on Linux, macOS, and Windows across Python 3.11–3.13, plus
SAST (CodeQL, Semgrep), SCA (SBOM + grype), and secret scanning. Lint, type checks,
the frontend, the PDF tests, the Linux core tests on Python 3.12, SCA, Semgrep and secret
scanning are required for a merge; the rest should pass too.

## Pull request guidelines

- **Branch** off `main` (e.g. `feat/...`, `fix/...`, `chore/...`, `docs/...`).
- **Keep changes focused.** One logical change per PR is easier to review.
- **Add tests** for new behavior and keep coverage at or above 90%.
- **Write in English.** Commit messages, PR titles, PR descriptions, code comments, and docs
  are all written in English so the project stays accessible to a global audience.
- **Commit messages** follow [Conventional Commits](https://www.conventionalcommits.org/),
  e.g. `feat(render): add Markdown table layout` or `fix(ingest): handle empty SPDX relationships`.
- **Update docs** (`README.md`, `docs/USER_GUIDE.md`) when behavior changes, and add a
  `CHANGELOG.md` entry under `[Unreleased]`.
- **Touching the UI or the notice theme?** Read [`docs/DESIGN.md`](docs/DESIGN.md) first. It
  covers the design tokens, the contrast bar the CI enforces, and three traps in the notice
  stylesheet that have already cost a fix each.

## Reporting bugs and requesting features

Planned work is listed in [ROADMAP.md](ROADMAP.md); check there before starting on a
larger change.

Use the [issue templates](https://github.com/sktelecom/onot/issues/new/choose). For
security issues, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Releasing (maintainers)

Releases are tag-driven. Pushing a `v*` tag triggers `.github/workflows/release.yml`:

1. Bump `version` in `pyproject.toml`, `src/onot/__init__.py`,
   `frontend/package.json`, and `electron/package.json`. In `CHANGELOG.md`, move the
   `[Unreleased]` notes under `## [x.y.z] - YYYY-MM-DD` and update the compare links at
   the bottom; CI fails if no section names the new version. Merge to `main`.
2. Tag and push, e.g. `git tag -a vX.Y.Z -m "onot X.Y.Z" && git push origin vX.Y.Z`.
3. The workflow builds the Windows and Apple silicon macOS installers, publishes a GitHub
   Release with generated notes, and attaches a CycloneDX SBOM
   (`onot-vX.Y.Z-sbom.cdx.json`). A last job attests the installers and the SBOM with
   SLSA build provenance and attaches the bundle
   (`onot-vX.Y.Z-provenance.sigstore.json`). Final tags (no hyphen) are also published to PyPI;
   pre-release tags (e.g. `vX.Y.Z-rc1`) build installers only.
4. Before announcing, install from the release on a Windows PC and a Mac, following
   [docs/WINDOWS_QA_CHECKLIST.md](docs/WINDOWS_QA_CHECKLIST.md) on Windows.

PyPI publishing uses **token-less Trusted Publishing (OIDC)**. One-time setup on
PyPI: add a trusted publisher for this project with owner `sktelecom`, repository
`onot`, workflow `release.yml`, and environment `pypi`.

### Security fixes

**A security fix is not released until its advisory is published.** Releasing
puts the patch on PyPI and in the release assets, where anyone can read it. Develop
the fix in the temporary private fork GitHub creates alongside the draft advisory and
merge that fork's PR when the fix is ready. That merge lands the patch on `main`
here, and it is a precondition for publishing: GitHub will not publish an advisory
while a PR is still open on the temporary fork. Publish, then release.

So the patch does sit on a public branch for the few minutes between the merge and
the publication, and GitHub's flow offers no way around it. Publish as soon as the
merge lands and keep that window short. The full procedure, with the commands, is in
[docs/SECURITY_ADVISORY_PROCESS.md](docs/SECURITY_ADVISORY_PROCESS.md).

### Building a release from a fork (fallback)

From August to October 2026 Actions could not start on this repository, and releases
were built on the `haksungjang/onot` fork instead (D-021). Actions works here again, so
this path is only a fallback. `release.yml` still accepts a
`workflow_call` for that case: `owner`/`repo` retarget the GitHub Release, `version`
names the tag, `publish` gates the upload, and `PUBLISH_TOKEN` carries write access to
this repository. The build checks out this repository's `main` by default and refuses
to run when the tag disagrees with the version in `pyproject.toml`. An upload that
starts on a fork authenticates to PyPI with an API token and carries no PEP 740
provenance.

## License

By contributing, you agree that your contributions are licensed under the
[Apache-2.0 License](LICENSE).
