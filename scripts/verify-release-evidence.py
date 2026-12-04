"""Verify the complete integration release evidence."""

import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path


EXPECTED_FILES = {
    "pironman5.zip",
    "build-metadata.json",
    "runtime-sbom.json",
    "runtime-dependencies.txt",
    "sbom-tooling-dependencies.txt",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root, commit):
    require(
        re.fullmatch(r"[a-f0-9]{40}", commit),
        "Invalid source commit",
    )

    checksums = root / "SHA256SUMS"

    require(
        checksums.is_file() and not checksums.is_symlink(),
        "Missing or unsafe checksum manifest",
    )

    records = {}

    for line in checksums.read_text().splitlines():
        match = re.fullmatch(
            r"([a-f0-9]{64})  ([A-Za-z0-9_.-]+)",
            line,
        )

        require(match, "Malformed checksum entry")

        digest, name = match.groups()

        require(
            name in EXPECTED_FILES,
            f"Unexpected evidence entry: {name}",
        )

        require(
            name not in records,
            f"Duplicate evidence entry: {name}",
        )

        records[name] = digest

    require(
        set(records) == EXPECTED_FILES,
        "Incomplete evidence manifest",
    )

    require(
        {path.name for path in root.iterdir()}
        == EXPECTED_FILES | {"SHA256SUMS"},
        "Unexpected or missing distribution files",
    )

    for name, digest in records.items():
        path = root / name

        require(
            path.is_file() and not path.is_symlink(),
            f"Missing or unsafe artifact: {name}",
        )

        actual = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()

        require(
            actual == digest,
            f"Checksum mismatch: {name}",
        )

    metadata = json.loads(
        (root / "build-metadata.json").read_text()
    )

    require(
        metadata["commit"] == commit,
        "Source commit mismatch",
    )

    require(
        metadata["integration"] == "pironman5",
        "Integration identity mismatch",
    )

    require(
        metadata["archive"] == "pironman5.zip",
        "Archive identity mismatch",
    )

    require(
        metadata["sha256"] == records["pironman5.zip"],
        "Archive metadata hash mismatch",
    )

    with zipfile.ZipFile(root / "pironman5.zip") as archive:
        names = archive.namelist()

        require(
            len(names) == len(set(names)),
            "Duplicate archive paths",
        )

        for name in names:
            parts = name.split("/")

            require(
                not any(
                    part in {"", ".", ".."}
                    or part.startswith(".")
                    for part in parts
                )
                and chr(92) not in name
                and not any(ord(c) < 32 for c in name),
                f"Unsafe archive path: {name}",
            )

        require(
            archive.testzip() is None,
            "Corrupt integration archive",
        )

        require(
            metadata["files"] == len(names),
            "Archive file count mismatch",
        )

        manifest = json.loads(
            archive.read("manifest.json")
        )

    require(
        manifest["domain"] == "pironman5",
        "Manifest domain mismatch",
    )

    require(
        manifest["version"] == metadata["version"],
        "Manifest version mismatch",
    )

    require(
        manifest["requirements"] == metadata["requirements"],
        "Manifest dependency mismatch",
    )

    sbom = json.loads(
        (root / "runtime-sbom.json").read_text()
    )

    require(
        sbom["bomFormat"] == "CycloneDX",
        "Unexpected SBOM format",
    )

    require(
        sbom["specVersion"] == "1.6",
        "Unexpected SBOM specification",
    )

    sdk_components = [
        component
        for component in sbom["components"]
        if component["name"] == "python-pironman"
    ]

    require(
        len(sdk_components) == 1,
        "Missing or ambiguous SDK component",
    )

    sdk_version = sdk_components[0]["version"]

    require(
        f"python-pironman=={sdk_version}"
        in manifest["requirements"],
        "SBOM SDK version mismatch",
    )

    dependencies = (
        root / "runtime-dependencies.txt"
    ).read_text().splitlines()

    require(
        f"python-pironman=={sdk_version}" in dependencies,
        "Runtime SDK inventory mismatch",
    )

    return {
        "integration": metadata["integration"],
        "version": metadata["version"],
        "source_commit": commit,
        "archive_sha256": records["pironman5.zip"],
        "verified_evidence_files": len(records),
        "sbom_components": len(sbom["components"]),
        "sdk_version": sdk_version,
        "status": "verified",
    }


if __name__ == "__main__":
    result = verify(
        Path(sys.argv[1]),
        sys.argv[2],
    )

    print(json.dumps(result, indent=2))
