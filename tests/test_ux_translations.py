"""Protect configuration UX translation coverage."""

import json
import unittest
from pathlib import Path


ROOT = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "pironman5"
)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def flatten(data, prefix=()):
    result = {}

    for key, value in data.items():
        current = prefix + (key,)

        if isinstance(value, dict):
            result.update(flatten(value, current))
        else:
            result[current] = value

    return result


class UXTranslationTests(unittest.TestCase):

    def setUp(self):
        self.canonical = flatten(load(ROOT / "strings.json"))
        self.english = flatten(
            load(ROOT / "translations/en.json")
        )
        self.german = flatten(
            load(ROOT / "translations/de.json")
        )

    def test_english_matches_canonical(self):
        self.assertEqual(self.canonical, self.english)

    def test_german_has_all_translation_keys(self):
        self.assertEqual(
            set(self.canonical),
            set(self.german),
        )

    def test_all_messages_are_nonempty_strings(self):
        for language in (
            self.canonical,
            self.english,
            self.german,
        ):
            for key, value in language.items():
                with self.subTest(key=key):
                    self.assertIsInstance(value, str)
                    self.assertTrue(value.strip())

    def test_ir_options_are_translated(self):
        required = (
            ("options", "step", "init", "data", "ir_enabled"),
            ("options", "step", "init", "data", "ir_device_id"),
            ("options", "error", "invalid_ir_device_id"),
        )

        for key in required:
            self.assertIn(key, self.english)
            self.assertIn(key, self.german)

    def test_connection_errors_include_recovery_guidance(self):
        for language in (self.english, self.german):
            for section in ("config", "options"):
                value = language[
                    (section, "error", "cannot_connect")
                ]

                self.assertIn("34001", value)
                self.assertIn("IP", value)

    def test_identity_errors_are_preserved(self):
        required = (
            "identity_mismatch",
            "identity_unavailable",
            "identity_confirmation_required",
            "identity_conflict",
            "confirm_current_endpoint",
        )

        for error in required:
            key = ("config", "error", error)

            self.assertIn(key, self.english)
            self.assertIn(key, self.german)

    def test_identity_confirmation_has_local_command(self):
        key = (
            "config",
            "error",
            "identity_confirmation_required",
        )

        for language in (self.english, self.german):
            self.assertIn(
                "/sys/class/net/eth0/address",
                language[key],
            )


if __name__ == "__main__":
    unittest.main()
