"""Build and validate a deterministic integration ZIP."""

import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path("custom_components/pironman5")
OUT = Path(sys.argv[1])

OUT.mkdir(parents=True, exist_ok=True)

manifest = json.loads(
    (ROOT / "manifest.json").read_text()
)

files = subprocess.check_output(
    ["git", "ls-files", "-z", "--", str(ROOT)],
    text=True,
).split(chr(0))

files = [name for name in files if name]

assert files

archive = OUT / "pironman5.zip"

forbidden = {
    ".git",
    ".env",
    ".venv",
    "__pycache__",
    "site-packages",
}

expected = set()

with zipfile.ZipFile(
    archive,
    "w",
    compression=zipfile.ZIP_DEFLATED,
    compresslevel=9,
) as package:
    for name in sorted(files):
        path = Path(name)
        relative = path.relative_to(ROOT).as_posix()
        parts = PurePosixPath(relative).parts

        # Known repository metadata is not runtime code.
        if (
            len(parts) == 1
            and parts[0] in {
                ".gitignore",
                ".gitattributes",
                ".editorconfig",
            }
            and path.is_file()
            and not path.is_symlink()
        ):
            print(f"Excluded repository metadata: {relative}")
            continue

        # Repository automation is not integration runtime code.
        if (
            len(parts) == 3
            and parts[:2] == (".github", "workflows")
            and path.suffix.lower() in {".yml", ".yaml"}
            and path.is_file()
            and not path.is_symlink()
        ):
            print(f"Excluded nested CI metadata: {relative}")
            continue


        assert not forbidden.intersection(parts), name
        assert ".." not in parts, name
        assert not path.is_symlink(), name
        assert path.is_file(), name
        assert not any(part.startswith(".") for part in parts), name
        assert chr(92) not in relative, name
        assert not any(ord(char) < 32 for char in relative), name

        allowed_suffixes = {
            ".py", ".json", ".yaml", ".yml",
            ".png", ".jpg", ".jpeg", ".svg", ".webp",
            ".md", ".txt",
        }

        allowed_license_names = {
            "LICENSE",
            "COPYING",
            "NOTICE",
        }

        assert (
            path.suffix.lower() in allowed_suffixes
            or (
                len(parts) == 1
                and path.name in allowed_license_names
            )
        ), name

        assert path.name.lower() not in {
            "credentials.json",
            "secrets.json",
            "secrets.yaml",
            "secrets.yml",
            "token.json",
            "private_key.json",
        }, name

        assert path.stat().st_size <= 10 * 1024 * 1024, name

        info = zipfile.ZipInfo(
            relative,
            date_time=(1980, 1, 1, 0, 0, 0),
        )

        info.create_system = 3
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED

        package.writestr(
            info,
            path.read_bytes(),
            compresslevel=9,
        )

        expected.add(relative)

with zipfile.ZipFile(archive) as package:
    names = package.namelist()

    assert len(names) == len(set(names))
    assert set(names) == expected
    assert package.testzip() is None

    for name in names:
        original = ROOT / name

        assert package.read(name) == original.read_bytes()

    installed_manifest = json.loads(
        package.read("manifest.json")
    )

    assert installed_manifest == manifest
    assert "__init__.py" in names

digest = hashlib.sha256(
    archive.read_bytes()
).hexdigest()

(OUT / "SHA256SUMS").write_text(
    f"{digest}  {archive.name}\n"
)

metadata = {
    "integration": manifest["domain"],
    "version": manifest["version"],
    "requirements": manifest["requirements"],
    "commit": subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True,
    ).strip(),
    "archive": archive.name,
    "sha256": digest,
    "files": len(expected),
}

(OUT / "build-metadata.json").write_text(
    json.dumps(metadata, indent=2) + "\n"
)

print(json.dumps(metadata, indent=2))
print("PASS: Deterministic integration package validated.")
