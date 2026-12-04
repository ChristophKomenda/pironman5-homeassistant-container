"""Reject mutable remote GitHub Actions references."""

import re
from pathlib import Path

pattern = re.compile(
    r"^\s*(?:-\s+)?uses:\s*(\S+)"
)

sha_reference = re.compile(
    r"[^@\s]+@[a-f0-9]{40}"
)

count = 0

for path in sorted(Path(".github/workflows").glob("*.y*ml")):
    for number, line in enumerate(
        path.read_text().splitlines(), 1
    ):
        match = pattern.match(line)

        if not match:
            continue

        reference = match.group(1).strip("'\"")

        if reference.startswith("./"):
            continue

        if not sha_reference.fullmatch(reference):
            raise SystemExit(
                f"{path}:{number}: mutable or unsupported "
                f"action reference: {reference}"
            )

        count += 1

if not count:
    raise SystemExit("No remote action references inspected")

print(f"PASS: {count} immutable remote action references.")
