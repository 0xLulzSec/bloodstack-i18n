#!/usr/bin/env python3
"""Fail-closed CLDR label gate for bloodstack-i18n (NN06-2).

The plural/ordinal/grouping/currency/clock tables are hand-coded
and unpinned: not generated from, or pinned to, a CLDR release.
Every CLDR mention on a public surface must therefore carry its
qualification (unpinned / hand-coded / provenance / modelled on /
not pinned / not generated / version not recorded) in the same
sentence, table row, or bullet. A bare claim -- a CLDR version
number presented as a pin, "follow the CLDR ... rules",
"matching CLDR", an ICU cross-check with no version recorded --
fails this gate. So does a missing/unreadable surface file, a
missing cldr_rules_version(), a version string that claims a
pin, or a README whose stated version string diverges from the
function's return value.

Surfaces: README.md, examples/README.md, the [Unreleased]
section of CHANGELOG.md plus any following section still marked
Unreleased (released sections are history and are not
rewritten), and // comments in i18n.blood.

Usage: cldr-label-gate.py [root]   (default: this script's dir)
       cldr-label-gate.py --self-test
Exit 0 = qualified everywhere; 1 = bare claim / missing surface.
"""

import pathlib
import re
import sys
import tempfile

QUALIFIERS = (
    "unpinned",
    "hand-coded",
    "hand-maintained",
    "hand-adjusted",
    "provenance",
    "modelled on",
    "modeled on",
    "not pinned",
    "not generated",
    "not a pin",
    "version not recorded",
    "no cldr version is claimed",
)

CLDR_WORD = re.compile(r"\bCLDR\b")
CLDR_VERSIONED = re.compile(r"cldr[- ]?\d", re.IGNORECASE)
ICU_CHECK = re.compile(r"(cross-checked|spot-checked) against ICU", re.IGNORECASE)
ICU_QUALIFIED = re.compile(r"version not recorded|ICU \d|version \d", re.IGNORECASE)


def units(text):
    """Yield (unit_text) sentences / table rows / bullets.

    Blank lines and table rows bound units; wrapped lines join.
    Sentences split on '. ' so a qualification in a neighbouring
    sentence does not rescue a bare claim.
    """
    blocks = []
    current = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if current:
                blocks.append(" ".join(current))
                current = []
            continue
        if stripped.startswith("|"):
            if current:
                blocks.append(" ".join(current))
                current = []
            blocks.append(stripped)
            continue
        if stripped.startswith("- ") and current:
            blocks.append(" ".join(current))
            current = [stripped]
            continue
        current.append(stripped)
    if current:
        blocks.append(" ".join(current))
    for block in blocks:
        for sentence in re.split(r"(?<=[.!?])\s+", block):
            if sentence.strip():
                yield sentence.strip()


def check_text(label, text, failures):
    for unit in units(text):
        low = unit.lower()
        qualified = any(q in low for q in QUALIFIERS)
        if (CLDR_WORD.search(unit) or CLDR_VERSIONED.search(unit)) and not qualified:
            failures.append(f"{label}: unqualified CLDR claim: {unit[:160]!r}")
        if ICU_CHECK.search(unit) and not ICU_QUALIFIED.search(unit):
            failures.append(f"{label}: ICU check without version: {unit[:160]!r}")


def unreleased_section(changelog):
    headings = list(re.finditer(r"^## \[[^\]]+\].*$", changelog, re.MULTILINE))
    for i, heading in enumerate(headings):
        if heading.group(0).startswith("## [Unreleased]"):
            end = len(changelog)
            for later in headings[i + 1:]:
                if "Unreleased" not in later.group(0):
                    end = later.start()
                    break
            return changelog[heading.end():end]
    return None


def comment_text(source):
    lines = []
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith("//"):
            lines.append(stripped[2:].strip())
        else:
            lines.append("")
    return "\n".join(lines)


def run(root):
    root = pathlib.Path(root)
    failures = []
    surfaces = {}
    for rel in ("README.md", "examples/README.md", "CHANGELOG.md", "i18n.blood"):
        path = root / rel
        try:
            surfaces[rel] = path.read_text(encoding="utf-8")
        except OSError as exc:
            failures.append(f"{rel}: surface missing/unreadable ({exc}); gate fails closed")
    if failures:
        return failures

    check_text("README.md", surfaces["README.md"], failures)
    check_text("examples/README.md", surfaces["examples/README.md"], failures)
    unreleased = unreleased_section(surfaces["CHANGELOG.md"])
    if unreleased is None:
        failures.append("CHANGELOG.md: no [Unreleased] section; gate fails closed")
    else:
        check_text("CHANGELOG.md [Unreleased]", unreleased, failures)
    check_text("i18n.blood comments", comment_text(surfaces["i18n.blood"]), failures)

    # Version function: present, honest, and README agrees with it.
    match = re.search(
        r"pub fn cldr_rules_version\(\) -> str \{\s*\"([^\"]+)\"\.clone\(\)",
        surfaces["i18n.blood"])
    if not match:
        failures.append("i18n.blood: cldr_rules_version() missing; gate fails closed")
    else:
        version = match.group(1)
        if "unpinned" not in version or "hand-coded" not in version:
            failures.append(
                f"i18n.blood: cldr_rules_version() {version!r} does not "
                "say unpinned + hand-coded")
        if version not in surfaces["README.md"]:
            failures.append(
                "README.md: stated CLDR rules version diverges from "
                f"cldr_rules_version() {version!r}")

    # Currency exponent source must be declared not-ISO at point of use.
    for rel in ("README.md", "i18n.blood"):
        if "not ISO 4217" not in surfaces[rel]:
            failures.append(f"{rel}: currency exponent not declared not ISO 4217")
    return failures


BARE_FIXTURES = (
    "| `vi` | `one` below 1 and at exactly 1 (CLDR 49), else `other` |",
    "The rules follow the CLDR cardinal rules for every language in the table.",
    "Ordinals follow the CLDR ordinal rules for the same languages.",
    "`kn-IN` keeps three-digit grouping, matching CLDR.",
    "CLDR plural rules, interpolation, and exact money formatting.",
    "The rest are cross-checked against ICU.",
)
QUALIFIED_FIXTURE = (
    "Hand-coded rules modelled on CLDR categories (unpinned, not "
    "pinned to a CLDR release); `vi` was hand-adjusted following "
    "CLDR 49 as a reference (provenance, not a pin), and the rest "
    "was spot-checked against ICU (version not recorded, unpinned)."
)


def self_test():
    failures = []
    for fixture in BARE_FIXTURES:
        found = []
        check_text("fixture", fixture, found)
        if not found:
            failures.append(f"self-test: bare fixture passed gate: {fixture!r}")
    found = []
    check_text("fixture", QUALIFIED_FIXTURE, found)
    if found:
        failures.append(f"self-test: qualified fixture failed gate: {found}")
    with tempfile.TemporaryDirectory(prefix="cldr-label-gate-selftest-") as empty:
        if not run(empty):
            failures.append("self-test: missing surfaces passed gate (vacuous)")
    return failures


def main(argv):
    if argv[1:] == ["--self-test"]:
        failures = self_test()
        label = "cldr label gate self-test"
    else:
        root = argv[1] if len(argv) > 1 else pathlib.Path(__file__).resolve().parent
        failures = run(root)
        label = "cldr label gate"
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"{label}: {len(failures)} failure(s)")
        return 1
    print(f"{label}: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
