"""Regression tests for the standalone Python library migration."""

import ast
import json
from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from pironman import PironmanAPIError, PironmanClient

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "pironman5"


def test_manifest_dependency():
    manifest = json.loads((ROOT / "manifest.json").read_text())
    assert "python-pironman==1.1.0a2" in manifest["requirements"]


def test_coordinator_uses_library():
    source = (ROOT / "coordinator.py").read_text()

    for method in (
        "async_get_device_info",
        "async_get_data",
        "async_get_config",
        "async_get_ips",
        "async_post",
    ):
        assert f"self.client.{method}(" in source
        assert callable(getattr(PironmanClient, method))

    assert "self.session.get(" not in source
    assert "self.session.post(" not in source


def test_config_flow_uses_library():
    source = (ROOT / "config_flow.py").read_text()

    assert "PironmanClient(" in source
    assert "client.async_get_device_info()" in source
    assert "PironmanError" in source


def test_existing_device_identity_preserved():
    source = (ROOT / "coordinator.py").read_text()

    assert "CONF_DEVICE_IDENTITY, self.host" in source


class UpdateFailed(Exception):
    pass


def load_method(name, namespace):
    tree = ast.parse((ROOT / "coordinator.py").read_text())

    cls = next(
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and node.name == "PironmanCoordinator"
    )

    method = next(
        node
        for node in cls.body
        if isinstance(node, ast.AsyncFunctionDef) and node.name == name
    )

    module = ast.Module(
        body=[method],
        type_ignores=[],
    )

    namespace = {
        "Any": object,
        "UpdateFailed": UpdateFailed,
        **namespace,
    }

    # Execute trusted local project source in an isolated test scope.
    exec(  # noqa: S102
        compile(module, "coordinator.py", "exec"),
        namespace,
    )

    return namespace[name]


async def test_write_delegation_and_refresh():
    coordinator = AsyncMock()

    coordinator.client.async_post.return_value = {"status": True}

    post = load_method("post", {})

    result = await post(
        coordinator,
        "set-rgb-brightness",
        {"brightness": 30},
    )

    assert result == {"status": True}

    coordinator.client.async_post.assert_awaited_once_with(
        "set-rgb-brightness",
        {"brightness": 30},
    )

    coordinator.async_request_refresh.assert_awaited_once()


async def test_failed_write_does_not_refresh():
    coordinator = AsyncMock()

    coordinator.client.async_post.side_effect = PironmanAPIError("Write rejected")

    post = load_method("post", {})

    with pytest.raises(UpdateFailed):
        await post(
            coordinator,
            "set-rgb-brightness",
            {"brightness": 30},
        )

    coordinator.async_request_refresh.assert_not_awaited()
