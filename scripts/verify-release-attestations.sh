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
