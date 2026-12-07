"""The app version must live in one place and agree with the release metadata."""

import pathlib
import re
import xml.etree.ElementTree as ET

import amphora

ROOT = pathlib.Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"\b\d+\.\d+\.\d+\b")


def test_pyproject_matches_package_version():
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', text, re.MULTILINE)
    assert match and match.group(1) == amphora.__version__


def test_newest_metainfo_release_is_package_version():
    tree = ET.parse(ROOT / "data" / "net.kndy.Amphora.metainfo.xml")
    first = tree.getroot().find("releases/release")
    assert first is not None and first.get("version") == amphora.__version__


def test_version_is_not_hard_coded_elsewhere():
    # Everything (e.g. the About dialog) must read amphora.__version__, so a
    # release bump can't leave a stale number behind.
    offenders = [
        f"{path.relative_to(ROOT)}:{n}: {line.strip()}"
        for path in (ROOT / "amphora").rglob("*.py")
        if path.name != "__init__.py" or path.parent.name != "amphora"
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if SEMVER.search(line) and "version" in line.lower()
    ]
    assert offenders == []
