"""Static regression checks for multiple Pironman config entries."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = ROOT / "custom_components" / "pironman5"


def test_multiple_config_entries_allowed():
    manifest = json.loads((COMPONENT / "manifest.json").read_text())
    assert manifest.get("single_config_entry") is not True


def test_unique_id_uses_api_identity():
    source = (COMPONENT / "config_flow.py").read_text()
    assert "async_set_unique_id" in source
    assert "async_set_unique_id(identity)" in source
    assert "_abort_if_unique_id_configured()" in source


def test_entities_use_config_entry_id():
    source = (COMPONENT / "sensor.py").read_text()
    assert 'f"{entry_id}_{key}"' in source


def test_device_registry_uses_host():
    source = (COMPONENT / "coordinator.py").read_text()
    assert "CONF_DEVICE_IDENTITY, self.host" in source


def test_manifest_version():
    manifest = json.loads((COMPONENT / "manifest.json").read_text())
    version = manifest["version"]
    parts = version.split(".")
    assert len(parts) == 3
    assert all(part.isascii() and part.isdecimal() for part in parts)

    changelog = (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text(
        encoding="utf-8"
    )
    assert f"## [{version}] - " in changelog


def test_minimum_home_assistant_version():
    """Verify the declared Home Assistant compatibility floor."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    metadata = json.loads((root / "hacs.json").read_text())

    assert metadata["homeassistant"] == "2026.11.1"
