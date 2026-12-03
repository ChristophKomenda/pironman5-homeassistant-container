"""Validate badge generation and evidence provenance."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate_quality_badges.py"

spec = importlib.util.spec_from_file_location(
    "quality_badges",
    SCRIPT,
)

badges = importlib.util.module_from_spec(spec)
spec.loader.exec_module(badges)


def quality_report():
    return {
        "schema_version": 1,
        "passed": True,
        "commit": "test-commit",
        "workflow_run": "123",
        "results": [
            {
                "scope": scope,
                "metric": metric,
                "measured": 99.01,
                "minimum": 98.0,
                "passed": True,
            }
            for scope in badges.SCOPES
            for metric in badges.METRICS
        ],
    }


def test_generate_badges(tmp_path):
    badges.generate(
        quality_report(),
        {"requirements": ["python-pironman==0.5.0"]},
        tmp_path,
        "test-commit",
        "123",
    )

    coverage = json.loads((tmp_path / "coverage.json").read_text())

    assert coverage["message"] == "99.01%"
    assert coverage["color"] == "brightgreen"

    gates = json.loads((tmp_path / "quality-gates.json").read_text())

    assert gates["message"] == "9/9"

    sdk = json.loads((tmp_path / "sdk.json").read_text())

    assert sdk["message"] == "0.5.0"

    evidence = json.loads((tmp_path / "quality-evidence.json").read_text())

    assert evidence == quality_report()
    assert len(list(tmp_path.glob("*.json"))) == 8


@pytest.mark.parametrize(
    "field,value",
    [
        ("passed", False),
        ("commit", "wrong-commit"),
        ("workflow_run", "999"),
        ("schema_version", 2),
    ],
)
def test_invalid_report(field, value):
    report = quality_report()
    report[field] = value

    with pytest.raises(ValueError):
        badges.validate_report(
            report,
            "test-commit",
            "123",
        )


def test_missing_metric():
    report = quality_report()
    report["results"].pop()

    with pytest.raises(ValueError):
        badges.validate_report(
            report,
            "test-commit",
            "123",
        )


def test_duplicate_metric():
    report = quality_report()
    report["results"].append(report["results"][0])

    with pytest.raises(ValueError):
        badges.validate_report(
            report,
            "test-commit",
            "123",
        )


@pytest.mark.parametrize("value", [-1, 101, float("nan")])
def test_invalid_coverage(value):
    report = quality_report()
    report["results"][0]["measured"] = value

    with pytest.raises(ValueError):
        badges.validate_report(
            report,
            "test-commit",
            "123",
        )


def test_threshold_regression():
    report = quality_report()
    report["results"][0]["measured"] = 90

    with pytest.raises(ValueError):
        badges.validate_report(
            report,
            "test-commit",
            "123",
        )


@pytest.mark.parametrize(
    "value,color",
    [
        (99, "brightgreen"),
        (95, "brightgreen"),
        (94, "green"),
        (85, "yellowgreen"),
        (75, "yellow"),
        (60, "orange"),
    ],
)
def test_badge_colors(value, color):
    assert badges.coverage_color(value) == color
