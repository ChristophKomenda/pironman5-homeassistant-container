"""Regression tests for guided API setup."""

import ast
import errno
import json
import socket
from pathlib import Path

import pytest
from pironman import (
    PironmanAPIError,
    PironmanConnectionError,
    PironmanResponseError,
    PironmanTimeoutError,
)

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "pironman5"


def load_error_classifier():
    """Load the actual classifier without importing Home Assistant."""
    tree = ast.parse((ROOT / "config_flow.py").read_text())
    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "connection_error_key"
    )
    module = ast.Module(body=[function], type_ignores=[])
    scope = {
        "errno": errno,
        "socket": socket,
        "PironmanAPIError": PironmanAPIError,
        "PironmanResponseError": PironmanResponseError,
        "PironmanTimeoutError": PironmanTimeoutError,
    }
    # Execute trusted local project source in an isolated test scope.
    exec(compile(module, "config_flow.py", "exec"), scope)  # noqa: S102
    return scope["connection_error_key"]


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (TimeoutError(), "connection_timeout"),
        (PironmanTimeoutError("timeout"), "connection_timeout"),
        (PironmanAPIError("HTTP error"), "invalid_api_response"),
        (PironmanResponseError("JSON error"), "invalid_api_response"),
        (ValueError("host"), "invalid_connection_details"),
        (
            ConnectionRefusedError(errno.ECONNREFUSED, "refused"),
            "connection_refused",
        ),
        (socket.gaierror("DNS"), "dns_error"),
        (PironmanConnectionError("offline"), "cannot_connect"),
    ],
)
def test_connection_error_classification(error, expected):
    assert load_error_classifier()(error) == expected


def test_wrapped_connection_refusal():
    error = PironmanConnectionError("offline")
    error.__cause__ = ConnectionRefusedError(errno.ECONNREFUSED, "refused")
    assert load_error_classifier()(error) == "connection_refused"


def test_wrapped_dns_failure():
    error = PironmanConnectionError("offline")
    error.__cause__ = socket.gaierror("DNS")
    assert load_error_classifier()(error) == "dns_error"


@pytest.mark.parametrize(
    "filename",
    ["strings.json", "translations/en.json", "translations/de.json"],
)
def test_guidance_translations(filename):
    data = json.loads((ROOT / filename).read_text())
    description = data["config"]["step"]["user"]["description"]
    assert "docs.sunfounder.com" in description
    assert "sunfounder/home-assistant-addon" in description
    for key in (
        "connection_timeout",
        "connection_refused",
        "dns_error",
        "invalid_api_response",
        "invalid_connection_details",
    ):
        assert data["config"]["error"][key]
