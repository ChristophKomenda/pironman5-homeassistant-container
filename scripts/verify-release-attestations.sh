#!/usr/bin/env bash

set -euo pipefail

DIST="${1:?Distribution directory required}"
COMMIT="${2:?Trusted source commit required}"
OUT="${3:?Verification output directory required}"

REPO="ChristophKomenda/pironman5-homeassistant-container"

WORKFLOW="$REPO/.github/workflows/secure-release.yml"

[[ "$COMMIT" =~ ^[a-f0-9]{40}$ ]]

mkdir -p "$OUT"

for FILE in pironman5.zip SHA256SUMS
do
  test -f "$DIST/$FILE"
  test ! -L "$DIST/$FILE"

  SUCCESS=0

  for ATTEMPT in 1 2 3 4 5
  do

    if gh attestation verify "$DIST/$FILE" \
      --repo "$REPO" \
      --signer-workflow "$WORKFLOW" \
      --source-ref refs/heads/main \
      --source-digest "$COMMIT" \
      --signer-digest "$COMMIT" \
      --deny-self-hosted-runners \
      --predicate-type https://slsa.dev/provenance/v1 \
      --format json \
      > "$OUT/$FILE.verification.json.tmp"
    then

      mv \
        "$OUT/$FILE.verification.json.tmp" \
        "$OUT/$FILE.verification.json"

      SUCCESS=1

      break
    fi

    echo "Verification attempt $ATTEMPT failed."

    if [ "$ATTEMPT" -lt 5 ]; then
      sleep 10
    fi

  done

  test "$SUCCESS" = "1"

  python - "$OUT/$FILE.verification.json" <<'PY'
import json
import sys

with open(sys.argv[1]) as file:
    data = json.load(file)

if not isinstance(data, list) or not data:
    raise SystemExit("No verified attestations returned")

print("PASS: Cryptographic attestation verified.")
PY

  # Export the original GitHub-issued attestation bundles.
  # Each JSONL entry is a complete Sigstore bundle.
  BUNDLE_DIR="$(mktemp -d "$OUT/bundle-download.XXXXXX")"
  SUBJECT="$(realpath "$DIST/$FILE")"

  (
    cd "$BUNDLE_DIR"

    gh attestation download "$SUBJECT" \
      --repo "$REPO" \
      --predicate-type https://slsa.dev/provenance/v1
  )

  python - "$BUNDLE_DIR" "$OUT" "$FILE" <<'BUNDLE_PY'
import json
import sys
from pathlib import Path

directory = Path(sys.argv[1])
output = Path(sys.argv[2])
subject = sys.argv[3]

files = list(directory.glob("*.jsonl"))

if len(files) != 1:
    raise SystemExit("Expected one attestation download")

bundles = [
    json.loads(line)
    for line in files[0].read_text().splitlines()
    if line.strip()
]

if not bundles:
    raise SystemExit("Empty attestation bundle")

for index, bundle in enumerate(bundles, start=1):
    if not isinstance(bundle, dict):
        raise SystemExit("Invalid bundle")

    if "mediaType" not in bundle:
        raise SystemExit("Missing Sigstore media type")

    target = output / f"{subject}.{index}.sigstore.json"

    target.write_text(
        json.dumps(bundle, indent=2) + "\\n"
    )
BUNDLE_PY

  VERIFIED_BUNDLES=0

  for BUNDLE in "$OUT/$FILE".*.sigstore.json
  do

    if gh attestation verify "$DIST/$FILE" \
      --bundle "$BUNDLE" \
      --repo "$REPO" \
      --signer-workflow "$WORKFLOW" \
      --source-ref refs/heads/main \
      --source-digest "$COMMIT" \
      --signer-digest "$COMMIT" \
      --deny-self-hosted-runners \
      --predicate-type https://slsa.dev/provenance/v1 \
      --format json > "$BUNDLE.verification.json.tmp"
    then

      mv "$BUNDLE.verification.json.tmp" \
        "$BUNDLE.verification.json"

      VERIFIED_BUNDLES=$((VERIFIED_BUNDLES + 1))

    else

      rm -f "$BUNDLE" "$BUNDLE.verification.json.tmp"

    fi

  done

  test "$VERIFIED_BUNDLES" -gt 0

  rm -rf "$BUNDLE_DIR"

  echo "PASS: Portable Sigstore bundle independently verified."

done

python scripts/verify-release-evidence.py \
  "$DIST" "$COMMIT" \
  > "$OUT/evidence-verification.json"

(
  cd "$OUT"
  sha256sum -- *.json > SHA256SUMS
  sha256sum -c SHA256SUMS
)

echo "PASS: Complete release verification."
