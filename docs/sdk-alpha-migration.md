# SDK alpha migration readiness

The currently published, hash-locked SDK remains `python-pironman==1.0.0`.
The SDK candidate is `1.1.0a1` (GitHub tag `v1.1.0-alpha.1`).
Do not change the pin or remove the compatibility parser until an actual
published, attested wheel is available.

## Migration checklist

1. Obtain the published SDK alpha wheel and verify the PyPI attestation against
   the existing python-pironman repository. Record the actual wheel SHA-256.
2. Update the integration manifest, runtime and typing inputs, exact wheel
   lock, runtime and typing dependency locks, and CI SHA256SUMS.
3. Run `python scripts/verify-sdk-pin.py <wheel>` with the downloaded wheel.
   This checks the exact version, lock consistency, digest and package metadata.
   The provenance job independently verifies the existing PyPI attestation.
4. Replace the local UPS parser import in `optional_metrics.py` with
   `from pironman.power import POWER_KEYS, PowerReading, power_measurements`
   and remove the temporary `power.py` only after the installed wheel exposes
   the complete contract. Keep the existing entity IDs.
5. Run native HA, HACS, Hassfest, quality, coverage, CodeQL,
   reproducible build, SBOM and provenance checks with that actual wheel.
6. Hardware-validate the Ultra/PiPower 5 and regress Max/Pro Max before
   a stable integration release.

No alpha package is published or installed by this preparation; no hash
placeholder, floating dependency, or attestation bypass is permitted.
