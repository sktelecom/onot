"""Vendor an SPDX license-list-data snapshot into a single bundle (JSON).

First-class air-gap requirement: bundle the full text of every license/exception so it works
completely without network access. Run on each release to refresh
`src/onot/license/data/licenses.json`.

The data comes from one tagged release archive of spdx/license-list-data, so a given version
always produces the same bundle and the refresh needs a single download.

Usage:
  python scripts/update_license_data.py              # latest release
  python scripts/update_license_data.py v3.29.0      # a specific tag
  python scripts/update_license_data.py --check      # exit 1 if newer, 2 if unreachable
"""

from __future__ import annotations

import io
import json
import os
import sys
import tarfile
import urllib.request
from pathlib import Path

REPO = "spdx/license-list-data"
OUT = Path(__file__).resolve().parents[1] / "src" / "onot" / "license" / "data" / "licenses.json"


def latest_tag() -> str:
    # Standard library only, so the scheduled check runs without installing anything.
    url = f"https://api.github.com/repos/{REPO}/releases/latest"
    headers = {"Accept": "application/vnd.github+json"}
    # Unauthenticated calls share a 60-per-hour limit per runner IP; a token avoids it.
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return str(json.load(resp)["tag_name"])


def bundled_version() -> str:
    return str(json.loads(OUT.read_text(encoding="utf-8")).get("licenseListVersion", ""))


def load_archive(tag: str) -> dict[str, dict]:
    """Return the archive's JSON files under json/, keyed by their path below json/."""
    import httpx  # dev dependency; not needed for --check

    url = f"https://github.com/{REPO}/archive/refs/tags/{tag}.tar.gz"
    resp = httpx.get(url, follow_redirects=True, timeout=120, trust_env=True)
    resp.raise_for_status()
    files: dict[str, dict] = {}
    with tarfile.open(fileobj=io.BytesIO(resp.content), mode="r:gz") as tar:
        for member in tar.getmembers():
            # <repo>-<version>/json/<path>.json; nothing is extracted to disk.
            parts = member.name.split("/", 1)
            if not member.isfile() or len(parts) < 2 or not parts[1].startswith("json/"):
                continue
            rel = parts[1][len("json/") :]
            if rel.endswith(".json") and rel.count("/") <= 1:
                fh = tar.extractfile(member)
                if fh is not None:
                    files[rel] = json.load(fh)
    return files


def build_bundle(files: dict[str, dict]) -> dict:
    idx = files["licenses.json"]
    exc_idx = files["exceptions.json"]

    licenses: dict[str, dict] = {}
    for entry in idx["licenses"]:
        lid = entry["licenseId"]
        detail = files.get(f"details/{lid}.json", {})
        licenses[lid] = {
            "name": entry.get("name", ""),
            "deprecated": bool(entry.get("isDeprecatedLicenseId", False)),
            "reference": entry.get("reference"),
            "text": detail.get("licenseText", ""),
        }

    exceptions: dict[str, dict] = {}
    for entry in exc_idx["exceptions"]:
        eid = entry["licenseExceptionId"]
        detail = files.get(f"exceptions/{eid}.json", {})
        exceptions[eid] = {
            "name": entry.get("name", ""),
            "deprecated": bool(entry.get("isDeprecatedLicenseId", False)),
            "reference": entry.get("reference"),
            "text": detail.get("licenseExceptionText", ""),
        }

    return {
        "licenseListVersion": idx["licenseListVersion"],
        "licenses": licenses,
        "exceptions": exceptions,
    }


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split(".") if part.isdigit())


def check() -> int:
    """0 when current, 1 when a newer list is out, 2 when the check itself could not run."""
    try:
        latest = latest_tag().lstrip("v")
    except OSError as exc:  # urllib's URLError and HTTPError are OSErrors
        print(f"could not read the latest SPDX license list release: {exc}", file=sys.stderr)
        return 2
    current = bundled_version()
    if _version_key(latest) > _version_key(current):
        print(f"bundled SPDX license list {current} is behind the latest release {latest}")
        return 1
    print(f"bundled SPDX license list {current} is current (latest release {latest})")
    return 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--check":
        return check()

    tag = argv[0] if argv else latest_tag()
    data = build_bundle(load_archive(tag))
    missing = [k for k, v in data["licenses"].items() if not v["text"]]
    missing += [k for k, v in data["exceptions"].items() if not v["text"]]
    if missing:
        print(f"no text for: {', '.join(sorted(missing))}", file=sys.stderr)
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )
    print(
        f"wrote {OUT}: {len(data['licenses'])} licenses, {len(data['exceptions'])} exceptions, "
        f"v{data['licenseListVersion']}, {OUT.stat().st_size} bytes"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
