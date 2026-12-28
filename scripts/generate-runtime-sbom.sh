#!/usr/bin/env bash

set -euo pipefail

OUT="${1:?Output directory required}"

mkdir -p "$OUT"

OUT="$(realpath "$OUT")"

VERSION="$(python scripts/verify-sdk-pin.py)"

WORK="$(mktemp -d)"

trap 'rm -rf "$WORK"' EXIT

python -m venv "$WORK/runtime"
python -m venv "$WORK/tooling"

RUNTIME="$WORK/runtime/bin/python"
TOOL="$WORK/tooling/bin/python"

"$RUNTIME" -m pip install \
  --require-hashes \
  --only-binary=:all: \
  -r requirements/ci/locks/runtime-py3.13.txt

"$RUNTIME" -m pip check

"$TOOL" -m pip install \
  --require-hashes \
  --only-binary=:all: \
  -r requirements/ci/locks/sbom-py3.13.txt

"$TOOL" -m pip check

"$WORK/tooling/bin/cyclonedx-py" environment \
  "$RUNTIME" \
  --spec-version 1.6 \
  --output-format JSON \
  --output-reproducible \
  --output-file "$OUT/runtime-sbom.json"

"$RUNTIME" -m pip freeze \
  > "$OUT/runtime-dependencies.txt"

"$TOOL" -m pip freeze \
  > "$OUT/sbom-tooling-dependencies.txt"

python - "$OUT/runtime-sbom.json" "$VERSION" <<'PY'
import json
import sys
from pathlib import Path

data = json.loads(
    Path(sys.argv[1]).read_text()
)

assert data["bomFormat"] == "CycloneDX"
assert data["specVersion"] == "1.6"

components = data["components"]

assert any(
    component["name"] == "python-pironman"
    and component["version"] == sys.argv[2]
    for component in components
)

print("PASS: CycloneDX 1.6 SBOM validated.")
print("SBOM components:", len(components))
PY
