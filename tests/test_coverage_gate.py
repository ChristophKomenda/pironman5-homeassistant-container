"""Regression tests for the CI coverage quality policy."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_coverage.py"

spec = importlib.util.spec_from_file_location(
    "coverage_gate",
    SCRIPT,
)

gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def create_reports(
    directory,
    covered_lines=98,
    covered_branches=97,
):
    report = {
        "totals": {
            "num_statements": 100,
            "covered_lines": covered_lines,
            "num_branches": 100,
            "covered_branches": covered_branches,
        }
    }

    for filename in gate.REPORTS.values():
        (directory / filename).write_text(json.dumps(report))


def policy():
    return {
        "thresholds": {
            scope: {
                "statement": 98,
                "branch": 97,
                "combined": 97.5,
            }
            for scope in gate.REPORTS
        }
    }


def test_baseline_passes(tmp_path):
    create_reports(tmp_path)

    results = gate.evaluate(tmp_path, policy())

    assert len(results) == 9
    assert all(row["passed"] for row in results)


def test_statement_regression_fails(tmp_path):
    create_reports(tmp_path, covered_lines=97)

    results = gate.evaluate(tmp_path, policy())

    assert not all(row["passed"] for row in results)
    assert any(not row["passed"] and row["metric"] == "statement" for row in results)


def test_branch_regression_fails(tmp_path):
    create_reports(tmp_path, covered_branches=96)

    results = gate.evaluate(tmp_path, policy())

    assert any(not row["passed"] and row["metric"] == "branch" for row in results)


def test_separate_scope_regression(tmp_path):
    create_reports(tmp_path)

    path = tmp_path / "coverage-ir-bridge.json"

    report = json.loads(path.read_text())
    report["totals"]["covered_branches"] = 96

    path.write_text(json.dumps(report))

    failed = [row for row in gate.evaluate(tmp_path, policy()) if not row["passed"]]

    assert failed
    assert all(row["scope"] == "ir_bridge" for row in failed)


def test_missing_report_fails(tmp_path):
    with pytest.raises(FileNotFoundError):
        gate.evaluate(tmp_path, policy())


def test_empty_report_fails(tmp_path):
    create_reports(tmp_path)

    path = tmp_path / "coverage.json"

    report = json.loads(path.read_text())
    report["totals"]["num_branches"] = 0

    path.write_text(json.dumps(report))

    with pytest.raises(ValueError):
        gate.evaluate(tmp_path, policy())


def test_invalid_threshold_fails(tmp_path):
    create_reports(tmp_path)

    config = policy()
    config["thresholds"]["combined"]["branch"] = 101

    with pytest.raises(ValueError):
        gate.evaluate(tmp_path, config)


def test_report_contains_results(tmp_path):
    create_reports(tmp_path)

    report = gate.markdown_report(gate.evaluate(tmp_path, policy()))

    assert "Engineering Quality Report" in report
    assert "PASS" in report
    assert "IR host bridge" in report
