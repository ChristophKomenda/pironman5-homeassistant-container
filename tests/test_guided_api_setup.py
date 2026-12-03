"""Regression tests for guided API setup."""

import ast
import errno
import json
import socket
from pathlib import Path
from urllib.parse import urlsplit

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
    assert "({linux_setup_url})" in description
    assert "({haos_setup_url})" in description
    assert "https://" not in description
    for key in (
        "connection_timeout",
        "connection_refused",
        "dns_error",
        "invalid_api_response",
        "invalid_connection_details",
    ):
        assert data["config"]["error"][key]


def test_setup_links():
    """Verify exact HTTPS hosts and installation paths."""
    tree = ast.parse((ROOT / "config_flow.py").read_text())

    assignment = next(
        node
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "API_SETUP_LINKS"
            for target in node.targets
        )
    )

    links = ast.literal_eval(assignment.value)

    expected = {
        "linux_setup_url": (
            "docs.sunfounder.com",
            "/projects/pironman5/en/latest/index.html",
        ),
        "haos_setup_url": (
            "github.com",
            "/sunfounder/home-assistant-addon",
        ),
    }

    assert set(links) == set(expected)

    for key, (host, path) in expected.items():
        parsed = urlsplit(links[key])

        assert parsed.scheme == "https"
        assert parsed.hostname == host
        assert parsed.path == path
        assert parsed.username is None
        assert parsed.password is None
        assert parsed.port is None
        assert not parsed.query
        assert not parsed.fragment
