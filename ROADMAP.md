# Roadmap

What the maintainers plan to work on next, roughly in order. It is a statement of intent,
not a promise of dates. If you want to pick something up, comment on the linked issue or
open one first so the work is not done twice.

## Release cadence

onot aims to release about once a quarter, with a patch release sooner when a security
fix or a wrong notice calls for one. Every change lands in `CHANGELOG.md` under
`[Unreleased]` first, so the next release notes are always visible there.

## Recently released

1.3.0 (December 2026) carried the ad-hoc signed macOS app, the cleared SBOM gate, SPDX
license list 3.29.0, the `NOASSERTION` fix and linear-time license resolution. See
`CHANGELOG.md` for the details.

## Next

- **SPDX 3.0 input.** Deferred in D-005 because spdx-tools has no SPDX 3 parser, which is
  still true of 0.8.5. The options are the generated `spdx-python-model` bindings, which
  are pre-1.0, or reading the subset of SPDX 3.0 JSON-LD a notice needs (packages,
  versions, license expressions, custom license texts) directly.
- **The described package in SPDX.** Generators such as syft list the scanned directory
  itself as a package, so the notice names it as a component without a license. CycloneDX
  keeps it in `metadata` instead. Dropping the described package needs care, because some
  generators list every package under `DESCRIBES`.
- **More generators in the test fixtures.** syft output is covered; Trivy, cdxgen and the
  SPDX exports of commercial scanners are not yet.
- **Windows code signing.** Installers are unsigned because a certificate costs money the
  project does not have. A free code-signing service for open source projects, such as
  SignPath Foundation, is the candidate.
- **Intel Mac build.** Releases are built for Apple silicon only (D-019). An x64 build
  would need a second macOS runner, because PyInstaller cannot build for the other
  architecture. It will be added if Intel Mac users ask for it.
- **Screen reader testing.** The app relies on the semantics of standard controls but has
  not been tried with VoiceOver or NVDA.

## Good first issues

Issues labelled
[good first issue](https://github.com/sktelecom/onot/labels/good%20first%20issue) are
small, self-contained, and come with enough context to start without knowing the whole
codebase.
