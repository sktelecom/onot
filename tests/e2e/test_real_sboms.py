# SPDX-FileCopyrightText: Kakao Corp. and SK telecom Co., Ltd.
# SPDX-License-Identifier: Apache-2.0

"""SBOMs written by a real generator, not by hand.

The fixtures are syft 1.55.0 scans of onot's own installed Python dependencies, once as
CycloneDX 1.7 JSON and once as SPDX 2.3 JSON, with local paths, file entries, author and
supplier contacts, and onot itself removed. They carry what generated SBOMs carry and hand-written examples do not: licenses
known only by a free-text name, `NOASSERTION` in place of a license text, and components with
no license at all.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from onot.ingest.registry import load_document
from onot.license import resolve_with_warnings
from onot.rendering import render

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "sbom"
CDX = FIXTURES / "syft-python.cdx.json"
SPDX = FIXTURES / "syft-python.spdx.json"
# SPDX lists the scanned directory as a package; CycloneDX keeps it in metadata.
SPDX_ROOT = ("onot-python-deps", "1.2.0")


def _resolved(path: Path):
    return resolve_with_warnings(load_document(path).document)


@pytest.mark.parametrize("path", [CDX, SPDX], ids=["cyclonedx", "spdx"])
def test_every_component_reaches_every_format(path):
    result = _resolved(path)
    doc = result.document
    assert len(doc.packages) >= 80
    outputs = [str(render(doc, fmt)) for fmt in ("text", "markdown", "html")]
    for pkg in doc.packages:
        for out in outputs:
            assert pkg.name in out


@pytest.mark.parametrize("path", [CDX, SPDX], ids=["cyclonedx", "spdx"])
def test_no_placeholder_is_printed_as_a_license_text(path):
    doc = _resolved(path).document
    for lic in doc.licenses:
        assert lic.text.strip().upper() not in {"NOASSERTION", "NONE"}, lic.license_id
    assert "\nNOASSERTION\n" not in str(render(doc, "text"))


@pytest.mark.parametrize("path", [CDX, SPDX], ids=["cyclonedx", "spdx"])
def test_a_license_without_text_is_always_reported(path):
    result = _resolved(path)
    for lic in result.document.licenses:
        if not lic.text.strip():
            assert f"missing license text for {lic.license_id}" in result.warnings


@pytest.mark.parametrize("path", [CDX, SPDX], ids=["cyclonedx", "spdx"])
def test_exact_spdx_names_take_the_standard_text(path):
    result = _resolved(path)
    by_name = {lic.name: lic for lic in result.document.licenses}
    assert "Permission is hereby granted" in by_name["MIT License"].text
    assert any(w.startswith("license text for LicenseRef-MIT") for w in result.warnings)
    # A loose name stays without text rather than being guessed.
    assert by_name["BSD"].text == ""


def test_both_formats_describe_the_same_components():
    def components(path: Path) -> set[tuple[str, str]]:
        return {(p.name, p.version) for p in load_document(path).document.packages}

    assert components(SPDX) - {SPDX_ROOT} == components(CDX)
