#!/usr/bin/env python3
"""Check this Kafka suite's packaging with Python stdlib (not a full YAML parser)."""

from pathlib import Path
import re
import sys

EXPECTED = {"kafka-" + suffix for suffix in (
    "engineering", "topic-audit", "consumer-lag", "perf-review", "schema-review",
    "security-audit", "connector-review", "dlq-review", "python-client",
    "shadowtraffic", "shadowtraffic-java")}


def validate(root):
    errors = []
    for name in sorted(EXPECTED):
        skill = root / name
        entry = skill / "SKILL.md"
        if not entry.is_file():
            errors.append(f"{name}: missing SKILL.md")
            continue
        text = entry.read_text()
        match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
        if not match:
            errors.append(f"{name}: invalid frontmatter boundaries")
            continue
        header, body = match.groups()
        if not re.search(rf"^name: {re.escape(name)}$", header, re.M):
            errors.append(f"{name}: folder/name mismatch")
        description = re.search(r"^description: (.+)$", header, re.M)
        if not description or not 1 <= len(description[1]) <= 1024:
            errors.append(f"{name}: missing or oversized description")
        if len(body.splitlines()) > 500:
            errors.append(f"{name}: body exceeds 500 lines")
        if "[TODO:" in body:
            errors.append(f"{name}: unfinished scaffold")
        license_file = skill / "LICENSE"
        if not license_file.is_file() or "Copyright (c) 2026 Lenses.io" not in license_file.read_text():
            errors.append(f"{name}: missing upstream license notice")
        ui = skill / "agents" / "openai.yaml"
        if not ui.is_file() or f"${name}" not in ui.read_text():
            errors.append(f"{name}: missing UI metadata/default invocation")
        cases = skill / "references" / "test-cases.md"
        if not cases.is_file() or not all(token in cases.read_text() for token in ("T1", "T2", "F1", "F2", "F3")):
            errors.append(f"{name}: missing positive/negative/functional evaluation cases")
        reachable = set()
        for md in skill.rglob("*.md"):
            content = md.read_text()
            for link in re.findall(r"\[[^\]]+\]\(([^)]+)\)", content):
                if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link) or link.startswith("#"):
                    continue
                target = (md.parent / link.split("#", 1)[0]).resolve()
                if not target.exists():
                    errors.append(f"{name}: broken local link in {md.name}: {link}")
                if md == entry:
                    reachable.add(target)
        for reference in (skill / "references").glob("*.md"):
            if reference.resolve() not in reachable:
                errors.append(f"{name}: reference not linked directly from entry: {reference.name}")
            if len(reference.read_text().splitlines()) > 100 and "## Contents" not in reference.read_text():
                errors.append(f"{name}: long reference needs contents: {reference.name}")
    return errors


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    errors = validate(root)
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print(f"PASS: {len(EXPECTED)} skills; structure, links, licenses, UI and eval-case presence checked.")
        print("Run skill-creator quick_validate.py separately for full YAML frontmatter validation.")
    sys.exit(bool(errors))
