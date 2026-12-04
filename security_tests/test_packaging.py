"""Test secure integration packaging in disposable repositories."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PACKAGER = (
    Path(__file__).resolve().parents[1]
    / "scripts/build-secure-release.py"
)


class PackagingSecurityTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.integration = (
            self.root / "custom_components/pironman5"
        )

        self.integration.mkdir(parents=True)

        self.git("init", "-q")

        (self.integration / "__init__.py").write_text("")

        (self.integration / "manifest.json").write_text(
            json.dumps({
                "domain": "pironman5",
                "version": "1.13.0",
                "requirements": ["python-pironman==0.8.0"],
            })
        )

        self.git("add", ".")

        self.git(
            "-c", "user.name=Security Test",
            "-c", "user.email=test@example.invalid",
            "commit", "-qm", "Fixture",
        )

    def git(self, *args):
        return subprocess.check_output(
            ["git", *args],
            cwd=self.root,
        )

    def run_build(self, name="dist"):
        return subprocess.run(
            [sys.executable, str(PACKAGER), name],
            cwd=self.root,
            capture_output=True,
            text=True,
        )

    def track(self, name, content="test"):
        path = self.integration / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        self.git("add", "-f", "--", str(path))

    def test_nested_ci_workflows_are_excluded(self):
        import zipfile

        self.track(
            ".github/workflows/validate.yml",
            "name: Validate",
        )

        result = self.run_build()

        self.assertEqual(
            result.returncode, 0, result.stderr
        )

        with zipfile.ZipFile(
            self.root / "dist/pironman5.zip"
        ) as package:
            self.assertFalse(
                any(
                    name.startswith(".github/")
                    for name in package.namelist()
                )
            )

    def test_reject_other_hidden_github_files(self):
        self.track(".github/credentials.json")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)

    def test_reject_non_workflow_file(self):
        self.track(".github/workflows/private.pem")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)

    def test_reject_nested_workflow_symlink(self):
        path = self.integration / ".github/workflows/bad.yml"

        path.parent.mkdir(parents=True)
        path.symlink_to("/etc/passwd")

        self.git("add", "--", str(path))

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)

    def test_known_repository_metadata_excluded(self):
        import zipfile

        metadata = (
            ".gitignore",
            ".gitattributes",
            ".editorconfig",
        )

        for name in metadata:
            self.track(name)

        result = self.run_build()

        self.assertEqual(
            result.returncode, 0, result.stderr
        )

        with zipfile.ZipFile(
            self.root / "dist/pironman5.zip"
        ) as package:
            for name in metadata:
                self.assertNotIn(
                    name, package.namelist()
                )

    def test_reject_unknown_hidden_metadata(self):
        self.track(".unknown-config")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(".unknown-config", result.stderr)

    def test_reject_metadata_symlink(self):
        path = self.integration / ".gitignore"
        path.symlink_to("/etc/passwd")

        self.git("add", "-f", "--", str(path))

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn(".gitignore", result.stderr)

    def test_reject_nested_gitignore(self):
        self.track("nested/.gitignore")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nested/.gitignore", result.stderr)

    def test_preserve_license_files(self):
        import zipfile

        names = ("LICENSE", "COPYING", "NOTICE")

        for name in names:
            self.track(name, "License information")

        result = self.run_build()

        self.assertEqual(
            result.returncode, 0, result.stderr
        )

        with zipfile.ZipFile(
            self.root / "dist/pironman5.zip"
        ) as package:
            for name in names:
                self.assertIn(name, package.namelist())
                self.assertEqual(
                    package.read(name),
                    b"License information",
                )

    def test_reject_unknown_extensionless_file(self):
        self.track("unknown_file")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unknown_file", result.stderr)

    def test_reject_license_symlink(self):
        path = self.integration / "LICENSE"
        path.symlink_to("/etc/passwd")

        self.git("add", "--", str(path))

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("LICENSE", result.stderr)

    def test_reject_single_backslash_path(self):
        self.track("unsafe" + chr(92) + "path.py")

        result = self.run_build()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unsafe", result.stderr)

    def test_valid_package(self):
        result = self.run_build()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_byte_identical_builds(self):
        self.assertEqual(self.run_build("one").returncode, 0)
        self.assertEqual(self.run_build("two").returncode, 0)

        self.assertEqual(
            (self.root / "one/pironman5.zip").read_bytes(),
            (self.root / "two/pironman5.zip").read_bytes(),
        )

    def test_reject_environment_file(self):
        self.track(".env")
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_private_key(self):
        self.track("private.pem")
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_credentials_json(self):
        self.track("credentials.json")
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_bytecode(self):
        self.track("module.pyc")
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_hidden_directory(self):
        self.track(".private/config.json")
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_symbolic_link(self):
        path = self.integration / "linked.py"
        path.symlink_to("/etc/passwd")

        self.git("add", "--", str(path))

        self.assertNotEqual(self.run_build().returncode, 0)

    def test_reject_oversized_file(self):
        self.track("large.txt", "x" * (10 * 1024 * 1024 + 1))
        self.assertNotEqual(self.run_build().returncode, 0)

    def test_untracked_files_are_not_packaged(self):
        import zipfile

        (self.integration / "untracked.json").write_text("{}")

        result = self.run_build()

        self.assertEqual(result.returncode, 0, result.stderr)

        with zipfile.ZipFile(
            self.root / "dist/pironman5.zip"
        ) as package:
            self.assertNotIn(
                "untracked.json",
                package.namelist(),
            )


if __name__ == "__main__":
    unittest.main()
