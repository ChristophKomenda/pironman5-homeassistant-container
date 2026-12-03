"""Generate Shields endpoint badges from verified CI evidence."""

import argparse
import json
import math
from pathlib import Path

SCOPES = (
    "combined",
    "integration",
    "ir_bridge",
)

METRICS = (
    "statement",
    "branch",
    "combined",
)


def coverage_color(value):
    if value >= 95:
        return "brightgreen"
    if value >= 90:
        return "green"
    if value >= 80:
        return "yellowgreen"
    if value >= 70:
        return "yellow"
    return "orange"


def write_badge(directory, filename, label, message, color):
    data = {
        "schemaVersion": 1,
        "label": label,
        "message": str(message),
        "color": color,
    }

    (directory / filename).write_text(json.dumps(data, indent=2) + "\n")


def validate_report(report, commit, run_id):
    if report["schema_version"] != 1:
        raise ValueError("Unsupported quality report schema")

    if report["passed"] is not True:
        raise ValueError("Coverage quality gate did not pass")

    if report["commit"] != commit:
        raise ValueError("Unexpected coverage report commit")

    if str(report["workflow_run"]) != str(run_id):
        raise ValueError("Unexpected workflow run")

    expected = {(scope, metric) for scope in SCOPES for metric in METRICS}

    results = {}

    for row in report["results"]:
        key = (row["scope"], row["metric"])

        if key not in expected or key in results:
            raise ValueError(f"Unexpected coverage result: {key}")

        value = row["measured"]
        minimum = row["minimum"]

        if (
            not math.isfinite(value)
            or not math.isfinite(minimum)
            or not 0 <= minimum <= 100
            or not 0 <= value <= 100
        ):
            raise ValueError(f"Invalid coverage result: {key}")

        if row["passed"] is not True or value + 1e-6 < minimum:
            raise ValueError(f"Failed coverage threshold: {key}")

        results[key] = value

    if set(results) != expected:
        raise ValueError("Incomplete coverage results")

    return results


def generate(report, manifest, directory, commit, run_id):
    results = validate_report(report, commit, run_id)

    sdk = next(
        requirement.split("==", 1)[1]
        for requirement in manifest["requirements"]
        if requirement.startswith("python-pironman==")
    )

    directory.mkdir(parents=True, exist_ok=True)

    badges = {
        "coverage.json": (
            "coverage",
            results["combined", "combined"],
        ),
        "ha-coverage.json": (
            "HA coverage",
            results["integration", "combined"],
        ),
        "ir-coverage.json": (
            "IR coverage",
            results["ir_bridge", "combined"],
        ),
        "branch-coverage.json": (
            "branch coverage",
            results["combined", "branch"],
        ),
    }

    for filename, (label, value) in badges.items():
        write_badge(
            directory,
            filename,
            label,
            f"{value:.2f}%",
            coverage_color(value),
        )

    write_badge(
        directory,
        "quality-gates.json",
        "quality gates",
        f"{len(results)}/{len(results)}",
        "brightgreen",
    )

    write_badge(
        directory,
        "typing.json",
        "typing",
        "strict",
        "brightgreen",
    )

    write_badge(
        directory,
        "sdk.json",
        "SDK",
        sdk,
        "blue",
    )

    (directory / "quality-evidence.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    generate(
        json.loads(args.report.read_text()),
        json.loads(args.manifest.read_text()),
        args.output,
        args.commit,
        args.run_id,
    )

    print("PASS: Verified quality badges generated")


if __name__ == "__main__":
    main()
