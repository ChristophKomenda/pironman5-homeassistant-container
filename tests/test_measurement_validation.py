"""Regression tests for malformed numeric API measurements."""

import importlib.util
from pathlib import Path

import pytest
from pironman import numeric_measurement as sdk_numeric_measurement

PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "pironman5"
    / "measurement.py"
)

SPEC = importlib.util.spec_from_file_location("pironman_measurement", PATH)

MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

numeric_measurement = MODULE.numeric_measurement


@pytest.mark.parametrize(
    "value",
    [
        0,
        1,
        -1,
        45.5,
        100.0,
        0.0,
        2**64,
        10**400,
        -(10**400),
    ],
)
def test_valid_measurements(value):
    """Preserve valid numeric readings."""
    result = numeric_measurement(value)

    assert result == value
    assert type(result) is type(value)


@pytest.mark.parametrize(
    "value",
    [
        None,
        True,
        False,
        float("nan"),
        float("inf"),
        float("-inf"),
        "invalid",
        "45.5",
        "",
        [],
        {},
    ],
)
def test_invalid_measurements(value):
    """Reject malformed readings instead of publishing them."""
    assert numeric_measurement(value) is None


def test_shared_sdk_contract():
    """Use exactly the SDK validator rather than a divergent copy."""
    assert numeric_measurement is sdk_numeric_measurement
