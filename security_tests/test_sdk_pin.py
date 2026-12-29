"""Regression tests for the SDK dependency and integrity preflight."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "verify_sdk_pin",
    Path(__file__).resolve().parents[1] / "scripts/verify-sdk-pin.py",
)
assert SPEC is not None and SPEC.loader is not None
sdk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdk)


class SDKPinTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.ci = self.root / "requirements/ci"
        (self.ci / "locks").mkdir(parents=True)
        self.manifest = self.root / "custom_components/pironman5/manifest.json"
        self.manifest.parent.mkdir(parents=True)
        self.version = "1.1.0a1"
        self.wheel = self.root / "sdk.whl"
        with zipfile.ZipFile(self.wheel, "w") as archive:
            archive.writestr(
                "python_pironman.dist-info/METADATA",
                f"Name: python-pironman\nVersion: {self.version}\n",
            )
        self.digest = hashlib.sha256(self.wheel.read_bytes()).hexdigest()
        self.pin = f"python-pironman=={self.version}"
        self.lock = f"{self.pin} --hash=sha256:{self.digest}\n"
        self.manifest.write_text(json.dumps({"requirements": [self.pin]}))
        for filename in ("runtime.in", "typing.in"):
            (self.ci / filename).write_text(self.pin + "\n")
        for filename in (
            "sdk-wheel.txt",
            "locks/runtime-py3.13.txt",
            "locks/typing-py3.14.txt",
            "locks/regression-py3.13.txt",
            "locks/coverage-py3.13.txt",
            "locks/native-coverage.txt",
        ):
            (self.ci / filename).write_text(self.lock)

    def test_exact_prerelease_pin_and_wheel(self):
        self.assertEqual(sdk.verify_pin(self.root), (self.version, self.digest))
        sdk.verify_wheel(self.wheel, self.version, self.digest)

    def test_mismatched_pin(self):
        (self.ci / "runtime.in").write_text("python-pironman==1.0.0\n")
        with self.assertRaises(ValueError):
            sdk.verify_pin(self.root)

    def test_mismatched_lock_hash(self):
        wrong = f"{self.pin} --hash=sha256:{'0' * 64}\n"
        for filename in (
            "runtime-py3.13.txt",
            "typing-py3.14.txt",
            "regression-py3.13.txt",
            "coverage-py3.13.txt",
            "native-coverage.txt",
        ):
            with self.subTest(filename=filename):
                path = self.ci / "locks" / filename
                path.write_text(wrong)
                with self.assertRaises(ValueError):
                    sdk.verify_pin(self.root)
                path.write_text(self.lock)

    def test_duplicate_manifest_pin(self):
        self.manifest.write_text(json.dumps({"requirements": [self.pin, self.pin]}))
        with self.assertRaises(ValueError):
            sdk.verify_pin(self.root)

    def test_wheel_digest_and_identity(self):
        with self.assertRaises(ValueError):
            sdk.verify_wheel(self.wheel, self.version, "0" * 64)
        with self.assertRaises(ValueError):
            sdk.verify_wheel(self.wheel, "1.0.0", self.digest)
