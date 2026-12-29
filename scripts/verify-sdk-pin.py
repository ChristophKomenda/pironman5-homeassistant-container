"""Verify the exact SDK pin across the integration and its hash-locked inputs."""

import hashlib
import json
import re
import sys
import zipfile
from email.parser import BytesParser
from pathlib import Path

NAME = "python-pironman"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+(?:(?:a|b|rc)[0-9]+)?"
PIN = re.compile(rf"{NAME}==({VERSION})")
HASH_PIN = re.compile(rf"{NAME}==({VERSION}) --hash=sha256:([a-f0-9]{{64}})")


def sdk_line(path: Path) -> str:
    """Require one unambiguous SDK requirement in a dependency input."""
    lines = [
        line.strip()
        for line in path.read_text().splitlines()
        if line.strip().lower().startswith(NAME)
    ]
    if len(lines) != 1:
        raise ValueError(f"Expected exactly one SDK pin in {path}")
    return lines[0]


def verify_pin(root: Path) -> tuple[str, str]:
    """Require the manifest, dependency inputs, and wheel locks to agree."""
    manifest = json.loads(
        (root / "custom_components/pironman5/manifest.json").read_text()
    )
    pins = [
        item for item in manifest["requirements"] if item.lower().startswith(NAME)
    ]
    match = PIN.fullmatch(pins[0]) if len(pins) == 1 else None
    if match is None:
        raise ValueError("Manifest must contain one exact SDK version")

    version = match.group(1)
    ci = root / "requirements/ci"
    for filename in ("runtime.in", "typing.in"):
        if sdk_line(ci / filename) != pins[0]:
            raise ValueError(f"SDK version mismatch in {filename}")

    wheel_line = sdk_line(ci / "sdk-wheel.txt")
    locked = HASH_PIN.fullmatch(wheel_line)
    if locked is None or locked.group(1) != version:
        raise ValueError("SDK wheel lock must match the manifest with one SHA-256")

    for filename in (
        "runtime-py3.13.txt",
        "typing-py3.14.txt",
        "regression-py3.13.txt",
        "coverage-py3.13.txt",
        "native-coverage.txt",
    ):
        if sdk_line(ci / "locks" / filename) != wheel_line:
            raise ValueError(f"SDK wheel hash or version mismatch in {filename}")

    return version, locked.group(2)


def verify_wheel(wheel: Path, version: str, expected_hash: str) -> None:
    """Check downloaded bytes and embedded distribution identity before attestation."""
    with wheel.open("rb") as stream:
        actual_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual_hash != expected_hash:
        raise ValueError("SDK wheel does not match the pinned SHA-256")

    with zipfile.ZipFile(wheel) as archive:
        metadata = [
            name for name in archive.namelist() if name.endswith(".dist-info/METADATA")
        ]
        if len(metadata) != 1:
            raise ValueError("Expected one wheel distribution metadata file")
        headers = BytesParser().parsebytes(archive.read(metadata[0]))
    if headers.get("Name") != NAME or headers.get("Version") != version:
        raise ValueError("SDK wheel metadata does not match the exact manifest pin")


def main() -> None:
    if len(sys.argv) > 2:
        raise SystemExit("Usage: verify-sdk-pin.py [wheel]")
    version, digest = verify_pin(Path.cwd())
    if len(sys.argv) == 2:
        verify_wheel(Path(sys.argv[1]), version, digest)
    print(version)


if __name__ == "__main__":
    main()
