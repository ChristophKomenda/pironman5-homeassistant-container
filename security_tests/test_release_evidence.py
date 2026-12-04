"""Regression tests for release evidence verification."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts/verify-release-evidence.py"
)

SPEC = importlib.util.spec_from_file_location(
    "release_evidence",
    SCRIPT,
)

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

COMMIT = "a" * 40


class ReleaseEvidenceTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)

        manifest = {
            "domain": "pironman5",
            "version": "1.13.0",
            "requirements": ["python-pironman==0.8.0"],
        }

        archive = self.root / "pironman5.zip"

        with zipfile.ZipFile(archive, "w") as package:
            package.writestr(
                "manifest.json",
                json.dumps(manifest),
            )

            package.writestr("__init__.py", "")

        metadata = {
            "integration": "pironman5",
            "version": "1.13.0",
            "requirements": manifest["requirements"],
            "commit": COMMIT,
            "archive": "pironman5.zip",
            "sha256": self.digest(archive),
            "files": 2,
        }

        self.write_json("build-metadata.json", metadata)

        self.write_json(
            "runtime-sbom.json",
            {
                "bomFormat": "CycloneDX",
                "specVersion": "1.6",
                "components": [
                    {
                        "name": "python-pironman",
                        "version": "0.8.0",
                    }
                ],
            },
        )

        (
            self.root / "runtime-dependencies.txt"
        ).write_text("python-pironman==0.8.0\n")

        (
            self.root / "sbom-tooling-dependencies.txt"
        ).write_text("cyclonedx-bom==7.5.0\n")

        self.refresh_checksums()

    def digest(self, path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def write_json(self, name, data):
        (self.root / name).write_text(json.dumps(data))

    def refresh_checksums(self):
        (self.root / "SHA256SUMS").write_text(
            "".join(
                f"{self.digest(self.root / name)}  {name}\n"
                for name in sorted(MODULE.EXPECTED_FILES)
            )
        )

    def verify(self):
        return MODULE.verify(self.root, COMMIT)

    def test_valid_evidence(self):
        result = self.verify()
        self.assertEqual(result["status"], "verified")

    def test_reject_modified_archive(self):
        (self.root / "pironman5.zip").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.verify()

    def test_reject_modified_sbom(self):
        (self.root / "runtime-sbom.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.verify()

    def test_reject_wrong_commit(self):
        with self.assertRaisesRegex(ValueError, "Source commit mismatch"):
            MODULE.verify(self.root, "b" * 40)

    def test_reject_missing_evidence(self):
        (self.root / "runtime-sbom.json").unlink()
        with self.assertRaises(ValueError):
            self.verify()

    def test_reject_duplicate_checksum(self):
        path = self.root / "SHA256SUMS"
        lines = path.read_text().splitlines()
        path.write_text("\n".join(lines + lines[:1]) + "\n")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.verify()

    def test_reject_path_traversal(self):
        path = self.root / "SHA256SUMS"
        path.write_text("a" * 64 + "  ../outside\n")
        with self.assertRaises(ValueError):
            self.verify()

    def test_reject_incomplete_manifest(self):
        path = self.root / "SHA256SUMS"
        lines = path.read_text().splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.verify()

    def test_reject_unexpected_artifact(self):
        (self.root / "unknown.txt").write_text("unexpected")
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.verify()

    def test_reject_sbom_dependency_mismatch(self):
        path = self.root / "runtime-sbom.json"
        data = json.loads(path.read_text())
        data["components"][0]["version"] = "0.1.0"
        self.write_json(path.name, data)
        self.refresh_checksums()

        with self.assertRaisesRegex(ValueError, "SBOM SDK"):
            self.verify()

    def test_reject_inventory_mismatch(self):
        (
            self.root / "runtime-dependencies.txt"
        ).write_text("python-pironman==0.1.0\n")

        self.refresh_checksums()

        with self.assertRaisesRegex(ValueError, "inventory"):
            self.verify()

    def test_reject_metadata_hash_mismatch(self):
        path = self.root / "build-metadata.json"
        data = json.loads(path.read_text())
        data["sha256"] = "b" * 64
        self.write_json(path.name, data)
        self.refresh_checksums()

        with self.assertRaisesRegex(ValueError, "metadata hash"):
            self.verify()

    def test_reject_evidence_symlink(self):
        path = self.root / "runtime-sbom.json"
        target = self.root.parent / self.root.name
        target = target / "runtime-dependencies.txt"

        path.unlink()
        path.symlink_to(target)

        self.refresh_checksums()

        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
