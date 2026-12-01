"""Regression tests for the device identity policy."""

import importlib.util
from pathlib import Path

import pytest

PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "pironman5"
    / "identity.py"
)

spec = importlib.util.spec_from_file_location(
    "pironman_identity_policy", PATH
)

identity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(identity)

MAC_A = "2c:cf:67:00:00:10"
MAC_B = "88:a2:9e:00:00:20"


@pytest.mark.parametrize(
    ("expected", "observed", "matches"),
    [
        (MAC_A, MAC_A, True),
        (MAC_A, MAC_A.upper(), True),
        (MAC_A, MAC_B, False),
        (MAC_A, None, False),
        (None, MAC_A, False),
        (None, None, False),
        ("invalid", "invalid", False),
        (MAC_A, "02:00:00:00:00:01", False),
    ],
)
def test_identity_match(expected, observed, matches):
    assert identity.identity_matches(
        expected, observed
    ) is matches


@pytest.mark.parametrize(
    ("host_a", "port_a", "host_b", "port_b", "matches"),
    [
        ("pironman.local", 34001, "PIRONMAN.LOCAL", 34001, True),
        ("pironman.local.", 34001, "pironman.local", 34001, True),
        ("192.0.2.10", 34001, "192.0.2.10", 34001, True),
        ("192.0.2.10", 34001, "192.0.2.20", 34001, False),
        ("192.0.2.10", 34001, "192.0.2.10", 8080, False),
    ],
)
def test_endpoint_match(
    host_a, port_a, host_b, port_b, matches
):
    assert identity.endpoint_matches(
        host_a, port_a, host_b, port_b
    ) is matches
