<p align="center">
  <img src="docs/images/logo.svg" alt="onot — OSS Notice Generator" width="300" />
</p>

[![CI](https://github.com/sktelecom/onot/actions/workflows/ci.yml/badge.svg)](https://github.com/sktelecom/onot/actions/workflows/ci.yml)
[![Security](https://github.com/sktelecom/onot/actions/workflows/security.yml/badge.svg)](https://github.com/sktelecom/onot/actions/workflows/security.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/sktelecom/onot/badge)](https://scorecard.dev/viewer/?uri=github.com/sktelecom/onot)
[![License](https://img.shields.io/github/license/sktelecom/onot)](LICENSE)

[![Latest release](https://img.shields.io/github/v/release/sktelecom/onot?sort=semver)](https://github.com/sktelecom/onot/releases/latest)
[![PyPI](https://img.shields.io/pypi/v/onot)](https://pypi.org/project/onot/)
[![Download for Windows](https://img.shields.io/badge/Download-Windows%20installer-0078D6?logo=windows&logoColor=white)](https://github.com/sktelecom/onot/releases/latest)

`onot` generates open source software notices (OSS Notice) from SBOM documents.
It reads [SPDX](https://spdx.dev) 2.x (JSON/YAML/Tag-Value/RDF),
[CycloneDX](https://cyclonedx.org) (JSON/XML), and Excel, and produces HTML, Text,
Markdown, and PDF notices. License texts are bundled, so it runs fully offline
(air-gapped), so your SBOM never leaves the machine. Jointly developed by Kakao and
SK telecom.

![onot app](docs/images/04-preview.png)

> User guide: [English](docs/USER_GUIDE.md)

## Download (desktop app)

No setup required. Grab the latest installer from
[Releases](https://github.com/sktelecom/onot/releases), open the app, and drop in an
SBOM file to preview and save a notice.

| System | File |
|--|--|
| Windows 10 or 11, 64-bit | `onot-Setup-x.y.z.exe` |
| macOS 12 or later, Apple silicon | `onot-x.y.z-arm64.dmg` |

Releases cover Windows and Apple silicon Macs. There is no build for Intel Macs; the
[CLI](#cli) runs there, and anywhere else Python 3.11 or later does. Linux is not
published either, but `pnpm -C electron run dist` on a Linux machine builds an AppImage
from the same configuration.

The installers are not signed with a publisher certificate, so each system asks you to
confirm the first launch. On Windows, SmartScreen may warn about an "unknown publisher":
choose **More info** then **Run anyway**. On macOS, open the app once, close the warning,
then go to **System Settings > Privacy & Security** and choose **Open Anyway** next to the
message about onot. See the [user guide](docs/USER_GUIDE.md#macos) for details.

Releases after 1.3.0 carry a signed build provenance attestation for their
installers and SBOM. With the [GitHub CLI](https://cli.github.com/), check that a
downloaded file was built by this repository's release workflow:

```bash
gh attestation verify onot-x.y.z-arm64.dmg --repo sktelecom/onot
```

The same attestation is attached to the release as
`onot-vX.Y.Z-provenance.sigstore.json`, so the check also works offline with
`--bundle onot-vX.Y.Z-provenance.sigstore.json`. This shows where the file came from;
it does not replace a publisher certificate, so the first-launch prompts above stay.

The desktop app is self-contained: it bundles everything it needs, so you do **not**
need Python or `pip`. The sections below (CLI, API, source build) are for developers
and automation only.

### Accessibility

The app is usable from the keyboard throughout, with a visible focus indicator on every
control. Colours meet the WCAG 2.2 AA contrast bar in both themes, which an axe-core
check enforces against the running app on every CI run. It ships light and dark themes
and follows the system setting by default, and it honours `prefers-reduced-motion`.
Screen reader support rests on the semantics of standard controls; it has not been
tested with VoiceOver or NVDA, so reports are welcome.

## CLI

```bash
pip install "onot[spdx,cyclonedx,excel,api]"   # from PyPI; add ,pdf for PDF output

# SBOM (format auto-detected) → notices in multiple formats
onot generate -i sbom.spdx.json -f html -f markdown --output-dir ./output

#   -f/--format      html | text | markdown | pdf (repeatable)
#   -o/--output-dir  directory to write into (default: output)
#   --lang           en (the only language at present)
#   --config         onot.yaml (company info, etc.)
#   --online         fetch missing license texts remotely (offline by default)
#   --strict         treat unknown licenses as errors (exit code 3)
#   --stdout         write a single text format to stdout
#   -q/--quiet       suppress warnings
#   --json           report the written files and warnings as JSON

onot init        # a commented onot.yaml to start from (-o PATH, --force to overwrite)
onot formats     # supported output formats
onot --version   # or: onot version
```

Warnings go to stderr, each on its own line, followed by a count by kind. A large SBOM
can produce hundreds, so `--quiet` drops them and `--json` puts the same information on
stdout for a caller that has to act on it:

```json
{
  "product": "example-product",
  "written": [{ "format": "html", "path": "output/OSS_Notice_example-product_20260101_120000.html" }],
  "warnings": ["no license information for foo 1.2.3"]
}
```

Each warning points at something the notice cannot get right on its own:

| Warning starts with | What it means for the notice |
|--|--|
| `no license information for` | The component is listed without a license. Check the SBOM. |
| `missing license text for` | The license is named but its text is not available offline. Use `--online`, or add the text to the SBOM. |
| `license text for ... taken from SPDX` | The SBOM gave only the license's name, which is exactly an SPDX name, so the standard SPDX text is used. Check it against the text the component ships. |
| `unparseable expression for` | The license expression could not be parsed and is kept as written. |
| `unknown license` | Neither SPDX nor the SBOM defines the identifier. With `--strict` this stops the run. |

Input format is auto-detected by extension and content (including SPDX JSON vs.
CycloneDX JSON). Excel input is an `.xlsx` in the SPDX spreadsheet layout, with the sheets
`Document Info` and `Package Info` and optionally `Extracted License Info`;
[tests/fixtures/sbom/example.spdx.xlsx](tests/fixtures/sbom/example.spdx.xlsx) is an
example. PDF output needs the `pdf` extra (`onot[pdf]`), which brings WeasyPrint;
WeasyPrint in turn needs the Pango libraries from the system (see its installation
guide). The desktop app uses a built-in converter instead.

Settings can also come from the environment, such as `ONOT_DEFAULT_LANG` or
`ONOT_COMPANY__ORGANIZATION`. A command-line option wins over `onot.yaml`, which wins
over the environment.

`onot generate --help` lists every option with examples. Exit codes, for scripting:

| Code | Meaning |
|--|--|
| 0 | Success |
| 1 | Other failure |
| 2 | Input could not be read or parsed, or an argument is invalid |
| 3 | License resolution failed |
| 4 | Invalid configuration |

## Local API (sidecar)

```bash
onot-sidecar --port 8765    # --host defaults to 127.0.0.1
# POST /api/parse    upload → parse result (uploads up to 25 MB)
# POST /api/render   upload + format/lang/company → notice
# GET  /api/formats, GET /healthz
```

## Desktop app (Electron)

In development the app loads the Vite dev server and starts the sidecar from the
repository's `.venv`, so set up the Python environment first (see
[CONTRIBUTING.md](CONTRIBUTING.md#development-setup)), then:

```bash
pnpm -C frontend install && pnpm -C frontend dev     # shell 1: http://localhost:5173
pnpm -C electron install && pnpm -C electron start   # shell 2: the app
```

To run the built frontend instead, build it and start the app with
`ONOT_FRONTEND_DIR=../frontend/dist`. To package:

```bash
pnpm -C electron run dist   # builds the frontend and the frozen sidecar (needs pyinstaller
                            # in .venv), then a .dmg / .exe / .AppImage for this machine
```

Upload → preview → download. All processing is local; the SBOM never leaves the machine.

## Development

```bash
bash scripts/gate.sh   # English-only check, ruff, mypy, pytest (cov ≥ 90), frontend, sidecar
```

Refresh license data with `python scripts/update_license_data.py` (bundles the latest
SPDX license-list-data release, or the tag given as an argument). The weekly
`license-data` workflow fails when a newer list is out. Design and decision records live
in `docs/2.0/` (TRACEABILITY.md, DECISIONS.md).

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for how to set up
your environment, run the checks, and open a pull request, and
[ROADMAP.md](ROADMAP.md) for what is planned next. Please also read our
[Code of Conduct](CODE_OF_CONDUCT.md). To report a security vulnerability, follow
[SECURITY.md](SECURITY.md) instead of opening a public issue.

## Maintainers

| Name | Company | Email |
|--|--|--|
| [Rogers](https://github.com/HyunMinH) | Kakao | um4825@gmail.com |
| [Haksung](https://github.com/haksungjang) | SK telecom | hakssung@gmail.com |

## License

[Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0)
