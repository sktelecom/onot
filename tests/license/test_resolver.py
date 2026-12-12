# SPDX-FileCopyrightText: Kakao Corp. and SK telecom Co., Ltd.
# SPDX-License-Identifier: Apache-2.0

"""LicenseResolver: air-gapped full-text fill, embedded ref, unknown, cache, remote fetch."""

from __future__ import annotations

import httpx
import pytest
import respx

from onot.domain.errors import UnknownLicenseError
from onot.domain.models import LicenseExpression, LicenseRef, NoticeDocument, Package
from onot.license.cache import DiskCache
from onot.license.catalog import SpdxLicenseCatalog
from onot.license.fetcher import RemoteLicenseFetcher
from onot.license.resolver import LicenseResolver

URL = "https://spdx.org/licenses"


def _doc(expr=None, refs=()):
    packages = ()
    if expr is not None:
        packages = (Package(name="p", version="1", license_concluded=LicenseExpression(raw=expr)),)
    return NoticeDocument(name="prod", packages=packages, license_refs=refs)


def test_airgap_fills_text_from_bundle_offline():
    # Fill full text from the bundle without network (offline, no fetcher)
    res = LicenseResolver().resolve(_doc("MIT"))
    lic = res.document.licenses[0]
    assert lic.license_id == "MIT"
    assert "Permission is hereby granted" in lic.text
    assert res.warnings == ()


def test_custom_ref_text_used():
    refs = (LicenseRef(identifier="LicenseRef-X", name="My X", extracted_text="CUSTOM"),)
    res = LicenseResolver().resolve(_doc("LicenseRef-X", refs))
    lic = res.document.licenses[0]
    assert (lic.license_id, lic.name, lic.text) == ("LicenseRef-X", "My X", "CUSTOM")


def test_exception_split_with_text():
    res = LicenseResolver().resolve(_doc("GPL-2.0-only WITH Classpath-exception-2.0"))
    ids = [lic.license_id for lic in res.document.licenses]
    assert ids == ["Classpath-exception-2.0", "GPL-2.0-only"]
    exc = next(lic for lic in res.document.licenses if lic.is_exception)
    assert exc.text


def test_unknown_lenient_warns():
    res = LicenseResolver(offline=True).resolve(_doc("Definitely-Not-A-License-1.0"))
    assert any("unknown license" in w for w in res.warnings)
    assert res.document.licenses[0].text == ""


def test_unknown_strict_raises():
    with pytest.raises(UnknownLicenseError):
        LicenseResolver(offline=True, strict=True).resolve(_doc("Definitely-Not-A-License-1.0"))


def test_cache_hit_offline(tmp_path):
    cache = DiskCache("v", base_dir=tmp_path)
    cache.set("Future-License-1.0", "FUTURE TEXT")
    res = LicenseResolver(offline=True, cache=cache).resolve(_doc("Future-License-1.0"))
    assert res.document.licenses[0].text == "FUTURE TEXT"
    assert res.warnings == ()


@respx.mock
def test_online_fetch_for_uncatalogued(tmp_path):
    respx.get(f"{URL}/Future-License-1.0.json").mock(
        return_value=httpx.Response(200, json={"licenseText": "NET TEXT"})
    )
    cache = DiskCache("v", base_dir=tmp_path)
    resolver = LicenseResolver(offline=False, cache=cache, fetcher=RemoteLicenseFetcher(backoff=0))
    res = resolver.resolve(_doc("Future-License-1.0"))
    assert res.document.licenses[0].text == "NET TEXT"
    assert cache.get("Future-License-1.0") == "NET TEXT"  # written to cache


def test_unparseable_expression_warns_and_keeps_raw():
    res = LicenseResolver(offline=True).resolve(_doc(")(garbage(("))
    assert any("unparseable expression" in w for w in res.warnings)


def test_deprecated_and_reference_propagated():
    # Directly verify is_deprecated/reference_url propagate from catalog -> License (M4 renderer dependency).
    # (Real SPDX deprecated ids get canonicalized by license-expression, so a custom catalog is used)
    catalog = SpdxLicenseCatalog(
        {
            "licenseListVersion": "x",
            "licenses": {
                "Dep-1.0": {
                    "name": "Dep",
                    "text": "t",
                    "reference": "http://ref",
                    "deprecated": True,
                }
            },
            "exceptions": {},
        }
    )
    res = LicenseResolver(catalog=catalog, offline=True).resolve(_doc("Dep-1.0"))
    lic = res.document.licenses[0]
    assert lic.license_id == "Dep-1.0"
    assert lic.is_deprecated is True
    assert lic.reference_url == "http://ref"


def test_catalog_entry_empty_text_falls_back_to_cache(tmp_path):
    # When the catalog has an entry but its text is empty, fall back to cache/remote (resolver defensive branch)
    catalog = SpdxLicenseCatalog(
        {
            "licenseListVersion": "x",
            "licenses": {"Foo-1.0": {"name": "Foo", "text": "", "reference": "r"}},
            "exceptions": {},
        }
    )
    cache = DiskCache("v", base_dir=tmp_path)
    cache.set("Foo-1.0", "CACHED FOO")
    res = LicenseResolver(catalog=catalog, cache=cache, offline=True).resolve(_doc("Foo-1.0"))
    lic = res.document.licenses[0]
    assert lic.name == "Foo"
    assert lic.text == "CACHED FOO"


@respx.mock
def test_offline_never_fetches_even_with_fetcher():
    # respx.mock active + no route registered: a real call would error. With offline, zero calls is required to pass.
    resolver = LicenseResolver(offline=True, fetcher=RemoteLicenseFetcher(backoff=0))
    res = resolver.resolve(_doc("Definitely-Not-A-License-1.0"))
    assert any("unknown license" in w for w in res.warnings)


@pytest.mark.parametrize("placeholder", ["NOASSERTION", "NONE", " noassertion ", ""])
def test_placeholder_ref_text_is_not_printed(placeholder):
    # syft writes extractedText NOASSERTION for a license it only knows by name; the notice
    # must not carry the word as if it were the license text.
    refs = (LicenseRef(identifier="LicenseRef-X", name="Some Name", extracted_text=placeholder),)
    res = LicenseResolver().resolve(_doc("LicenseRef-X", refs))
    assert res.document.licenses[0].text == ""
    assert res.warnings == ("missing license text for LicenseRef-X",)


def test_ref_without_text_takes_standard_text_by_exact_spdx_name():
    refs = (
        LicenseRef(
            identifier="LicenseRef-MIT-License", name="MIT License", extracted_text="NOASSERTION"
        ),
    )
    res = LicenseResolver().resolve(_doc("LicenseRef-MIT-License", refs))
    lic = res.document.licenses[0]
    assert lic.license_id == "LicenseRef-MIT-License"
    assert "Permission is hereby granted" in lic.text
    assert res.warnings == (
        "license text for LicenseRef-MIT-License taken from SPDX MIT, "
        "matched by its name 'MIT License'; check it against the text the component ships",
    )


def test_ref_with_its_own_text_is_never_replaced_by_name():
    refs = (LicenseRef(identifier="LicenseRef-M", name="MIT License", extracted_text="OWN TEXT"),)
    res = LicenseResolver().resolve(_doc("LicenseRef-M", refs))
    assert res.document.licenses[0].text == "OWN TEXT"
    assert res.warnings == ()


@pytest.mark.parametrize("loose", ["Apache 2.0", "BSD", "PSFL", "MIT"])
def test_loose_names_are_not_guessed(loose):
    refs = (LicenseRef(identifier="LicenseRef-L", name=loose, extracted_text=""),)
    res = LicenseResolver().resolve(_doc("LicenseRef-L", refs))
    assert res.document.licenses[0].text == ""
    assert res.warnings == ("missing license text for LicenseRef-L",)


def test_shared_license_scales_linearly():
    # Most components of a real SBOM share a handful of licenses (npm is mostly MIT). The
    # back-reference list used to be checked for duplicates by a linear scan, which took
    # about 17 s for 10,000 components on one license; it now takes a fraction of a second.
    import time

    n = 20_000
    packages = tuple(
        Package(name=f"p{i}", version="1", license_concluded=LicenseExpression(raw="MIT"))
        for i in range(n)
    )
    start = time.perf_counter()
    res = LicenseResolver().resolve(NoticeDocument(name="big", packages=packages))
    elapsed = time.perf_counter() - start
    assert len(res.document.licenses[0].used_by) == n
    assert elapsed < 10, f"resolving {n} packages on one license took {elapsed:.1f}s"


def test_used_by_keeps_first_seen_order_without_duplicates():
    packages = tuple(
        Package(name=name, version="1", license_concluded=LicenseExpression(raw=expr))
        for name, expr in [("b", "MIT"), ("a", "MIT AND MIT"), ("b", "MIT")]
    )
    res = LicenseResolver().resolve(NoticeDocument(name="d", packages=packages))
    assert [r.name for r in res.document.licenses[0].used_by] == ["b", "a"]
