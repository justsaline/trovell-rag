"""
tests/test_version.py

The version number lives in two places: `pyproject.toml`, which the build
reads, and `trovell/__init__.py`, which the running package exposes.

They are two copies of one fact, and the release workflow only checks
one of them: it compares the tag against `pyproject.toml` and fails if
they differ. If `__init__.py` drifts, the tag check passes, the wheel
is published, and `trovell version` prints a number that is not the one
that was released. Nothing would notice — until someone reports that
the installed version does not match the release notes.

So the two are checked against each other here. This test fails on a
release commit that bumped one and not the other, which is exactly when
the drift is cheap to fix.

It also checks that the version is a plain dotted number. A version
that is not parseable as one is a version that `pip` and the packaging
tools will disagree about.
"""
from __future__ import annotations

import re
from pathlib import Path

import trovell

REPO_ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = REPO_ROOT / "pyproject.toml"

# The version as the packaging tools parse it: `MAJOR.MINOR.PATCH`,
# optionally with a pre-release or a local segment after it.
PEP440 = re.compile(
    r"^(\d+)\.(\d+)\.(\d+)"
    r"((a|b|rc)\d+)?"
    r"(\.post\d+)?"
    r"(\.dev\d+)?"
    r"(\+[a-zA-Z0-9.]+)?$"
)


def _pyproject_version() -> str:
    """The version the build reads, out of pyproject.toml."""
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"', text, re.M)
    assert match is not None, "pyproject.toml has no version line"
    return match.group(1)


def test_the_two_versions_are_the_same():
    """The package must report the version that was built."""
    assert trovell.__version__ == _pyproject_version()


def test_the_version_is_parseable():
    """A version the packaging tools can read is a version that ships."""
    version = _pyproject_version()
    assert PEP440.match(version), (
        f"{version!r} is not a version the packaging tools understand"
    )


def test_the_changelog_has_a_section_for_this_version():
    """The changelog carries the notes for the version in the tree.

    A version that was bumped without its release notes written is a
    release nobody can find out what changed in. This is the failure the
    release notes exist to prevent, so it is checked rather than
    remembered.
    """
    version = _pyproject_version()
    text = (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{version}]" in text, (
        f"CHANGELOG.md has no section for {version}"
    )


def test_the_readme_does_not_claim_a_different_version():
    """The README must not quote a version that is not the one in the tree.

    The README carries the version in a couple of places, and a stale
    one is worse than none: it is the number a reader compares against
    what they installed.
    """
    version = _pyproject_version()
    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    quoted = set(re.findall(r"v(\d+\.\d+\.\d+)", text))
    stale = {v for v in quoted if v != version}
    assert not stale, (
        f"the README quotes version(s) {sorted(stale)}; the tree is {version}"
    )
