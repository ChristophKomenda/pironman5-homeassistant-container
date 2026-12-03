"""Enforce measured production-code coverage thresholds."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

REPORTS = {
    "combined": "coverage.json",
    "integration": "coverage-integration.json",
    "ir_bridge": "coverage-ir-bridge.json",
}

LABELS = {
    "combined": "Entire project",
    "integration": "Home Assistant integration",
    "ir_bridge": "IR host bridge",
}


def read_metrics(path):
    report = json.loads(path.read_text())
    totals = report["totals"]

    statements = totals["num_statements"]
    branches = totals["num_branches"]
    covered_lines = totals["covered_lines"]
    covered_branches = totals["covered_branches"]

    if statements <= 0 or branches <= 0:
        raise ValueError(f"Empty coverage scope: {path}")

    if not (0 <= covered_lines <= statements and 0 <= covered_branches <= branches):
        raise ValueError(f"Invalid coverage counts: {path}")

    return {
        "statement": 100 * covered_lines / statements,
        "branch": 100 * covered_branches / branches,
        "combined": (
            100 * (covered_lines + covered_branches) / (statements + branches)
        ),
    }


def evaluate(report_dir, policy):
    results = []

    for scope, filename in REPORTS.items():
        measured = read_metrics(report_dir / filename)
        thresholds = policy["thresholds"][scope]

        for metric, value in measured.items():
            minimum = thresholds[metric]

            if not math.isfinite(minimum) or not 0 <= minimum <= 100:
                raise ValueError(f"Invalid threshold: {scope}/{metric}")

            results.append(
                {
                    "scope": scope,
                    "metric": metric,
                    "measured": round(value, 6),
                    "minimum": minimum,
                    "passed": value + 1e-9 >= minimum,
                }
            )

    return results


def markdown_report(results):
    passed = all(row["passed"] for row in results)

    rows = [
        "# Engineering Quality Report",
        "",
        f"Coverage quality gate: **{'PASS' if passed else 'FAIL'}**",
        "",
        "| Scope | Metric | Measured | Minimum | Result |",
        "| --- | --- | ---: | ---: | --- |",
    ]

    for row in results:
        scope = LABELS[row["scope"]]
        metric = row["metric"].title()
        measured = row["measured"]
        minimum = row["minimum"]
        status = "PASS" if row["passed"] else "FAIL"

        rows.append(
            f"| {scope} | {metric} | {measured:.2f}% | {minimum:.1f}% | {status} |"
        )

    rows.extend(
        [
            "",
            "## Measurement methodology",
            "",
            "- Combined unit and native Home Assistant coverage.",
            "- Statement and branch coverage evaluated separately.",
            "- Test files excluded from production-code coverage.",
            "- Native validation uses an isolated HA runtime.",
            "- Coverage is not a guarantee of defect-free software.",
            "- This report is not official Home Assistant certification.",
        ]
    )

    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--report-dir",
        type=Path,
        default=Path("."),
    )

    parser.add_argument(
        "--policy",
        type=Path,
        default=Path(".coverage-policy.json"),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("."),
    )

    args = parser.parse_args()

    try:
        policy = json.loads(args.policy.read_text())

        if policy["schema_version"] != 1:
            raise ValueError("Unsupported policy schema")

        results = evaluate(args.report_dir, policy)

    except (OSError, ValueError, KeyError, TypeError) as err:
        print(
            f"Coverage evidence validation failed: {err}",
            file=sys.stderr,
        )
        return 2

    passed = all(row["passed"] for row in results)

    args.output_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary = markdown_report(results)

    evidence = {
        "schema_version": 1,
        "passed": passed,
        "commit": os.environ.get("GITHUB_SHA"),
        "workflow_run": os.environ.get("GITHUB_RUN_ID"),
        "baseline": policy["baseline"],
        "results": results,
    }

    (args.output_dir / "coverage-quality-report.json").write_text(
        json.dumps(evidence, indent=2) + "\n"
    )

    (args.output_dir / "coverage-quality-report.md").write_text(summary)

    print(summary)

    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary_path, "a") as file:
            file.write("\n" + summary)

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
