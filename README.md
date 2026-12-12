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
| macOS 12 or later | `onot-x.y.z.dmg` |

Releases cover Windows and macOS. Linux is not published, but `pnpm -C electron run dist`
on a Linux machine builds an AppImage from the same configuration.

The installers are not signed with a publisher certificate, so each system asks you to
confirm the first launch. On Windows, SmartScreen may warn about an "unknown publisher":
choose **More info** then **Run anyway**. On macOS, open the app once, close the warning,
then go to **System Settings > Privacy & Security** and choose **Open Anyway** next to the
message about onot. See the [user guide](docs/USER_GUIDE.md#macos) for details.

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

#   -f/--format   html | text | markdown | pdf (repeatable)
#   --lang        en (the only language at present)
#   --config      onot.yaml (company info, etc.)
#   --online      fetch missing license texts remotely (offline by default)
#   --stdout      write a single text format to stdout
#   -q/--quiet    suppress warnings
#   --json        report the written files and warnings as JSON

onot init        # a commented onot.yaml to start from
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

Input format is auto-detected by extension and content (including SPDX JSON vs.
CycloneDX JSON). PDF output needs `pip install ".[pdf]"` (WeasyPrint); the desktop app
uses a built-in converter.

`onot generate --help` lists every option with examples. Exit codes, for scripting:

| Code | Meaning |
|--|--|
| 0 | Success |
| 1 | Other failure |
| 2 | Input could not be read or parsed |
| 3 | License resolution failed |
| 4 | Invalid configuration |

## Local API (sidecar)

```bash
onot-sidecar --port 8765
# POST /api/parse    upload → parse result
# POST /api/render   upload + format/lang/company → notice
# GET  /api/formats, GET /healthz
```

## Desktop app (Electron)

```bash
pnpm -C frontend install && pnpm -C frontend build
pnpm -C electron install && pnpm -C electron start   # dev
pnpm -C electron run dist                            # package (.dmg/.exe/.AppImage)
```

Upload → preview → download. All processing is local; the SBOM never leaves the machine.

## Development

```bash
bash scripts/gate.sh   # lint + pytest (cov ≥ 90) + frontend build/test + electron sidecar test
```

Refresh license data with `python scripts/update_license_data.py` (bundles the latest
SPDX license-list-data release, or the tag given as an argument). The weekly
`license-data` workflow fails when a newer list is out. Design and decision records live in `docs/2.0/`
(TRACEABILITY.md, DECISIONS.md).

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
