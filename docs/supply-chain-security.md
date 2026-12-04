# Supply chain security

## SDK dependency

The integration uses python-pironman 0.8.0.

CI verifies the published SDK wheel against its PyPI
attestation and expected GitHub repository identity.

This verification does not yet constrain every dependency
installation performed by Home Assistant.

## Integration distribution

The secure build workflow creates a deterministic ZIP
from tracked integration files.

It validates file contents, archive paths and checksums.
Two consecutive builds are compared for equality.

Builds from main receive GitHub build provenance
attestations.

The standard HACS installation mechanism remains
unchanged until ZIP installation compatibility is validated.

## Security analysis

GitHub CodeQL Default Setup and OpenSSF Scorecard
provide automated security assessment evidence.

The repository retains GitHub-managed CodeQL Default
Setup rather than maintaining a conflicting advanced
CodeQL workflow.

These assessments do not guarantee absence of defects
or constitute a security certification.

## Trust boundaries

- Home Assistant runtime and package installation.
- Local vendor HTTP REST API.
- GitHub-hosted CI infrastructure.
- Verification tooling and its dependencies.
- Third-party GitHub Actions and their internal dependencies.
- Maintainer accounts and repository settings.
- Independent review and release authorization.

The vendor REST API must remain on a trusted network.

The integration does not automatically verify GitHub
artifact attestations during normal HACS installation.

## Dependency integrity and packaging gates

The native registry CI verifies the exact published SDK
wheel hash before installation.

The Home Assistant validation image is pinned to a
previously observed image digest.

Dependency lock candidates are resolved independently
for the Python environments used by CI. Each generated
lock is validated in a fresh virtual environment with
pip hash checking enabled before adoption.

The secure integration build enforces immutable remote
workflow action references and packaging regression tests.

Archive safeguards reject hidden paths, symbolic links,
unsupported file types, selected credential filenames
and oversized files.

These filename and content-type checks are defense in
depth, not a general-purpose secret scanner.

The resolver bootstrap, native coverage dependencies,
remaining CI dependency installations and complete SBOM
generation require additional validation before release.

Recognized top-level license and notice files
(LICENSE, COPYING and NOTICE) are explicitly
permitted in the integration distribution.

License content is preserved without modification.
Unknown extensionless files and symbolic links
remain prohibited.

## Home Assistant typing dependency exception

The full Home Assistant typing environment requires
dependencies for which compatible binary wheels may
not be available.

Source distributions are therefore permitted during
typing lock generation and validation.

Hash checking remains mandatory.

All other dependency groups retain their wheel-only
installation policy.

Source distribution build dependencies constitute
an additional trust boundary and require separate
hardening before claiming fully locked builds.

## Adopted dependency locks

Validated Linux CI dependency locks are maintained
separately for Python 3.13 and Python 3.14.

Regression, coverage, static analysis, typing and
provenance workflows install dependencies with
mandatory hash verification.

The SDK dependency is restricted to the independently
verified python-pironman 0.8.0 wheel hash.

Native coverage uses the corresponding locked
coverage version and published distribution hashes.

The native Home Assistant image remains digest-pinned.

The strict typing environment permits hash-verified
source distributions. Their isolated build dependencies
remain an additional trust boundary.

## Software bill of materials

The secure integration build generates a CycloneDX 1.6
SBOM from an isolated SDK runtime environment.

The SBOM generator itself uses a separate hash-locked
tooling environment.

The SBOM describes the resolved SDK runtime dependency
environment, not every dependency installed in Home
Assistant or the IR host bridge.

The release evidence includes dependency inventories,
build metadata and SHA-256 checksums.

## Cryptographic release evidence verification

The secure integration workflow attests both the
integration ZIP and its SHA-256 evidence manifest.

The manifest binds the distribution to its SBOM,
runtime inventory, tooling inventory and build metadata.

A separate verification job uses read-only repository
and attestation permissions. It verifies:

- Repository identity.
- Signing workflow identity.
- Main branch source reference.
- Expected source and signer commit.
- GitHub-hosted runner provenance.
- SLSA provenance predicate.
- Cryptographic artifact integrity.
- Complete evidence manifest integrity.
- Archive and manifest consistency.
- SDK version consistency across evidence files.

Attestation and cryptographic verification run only
on main. Pull requests validate the evidence structure
and security regression tests without signing privileges.

The verification job produces machine-readable evidence.

Checksum validation alone does not establish provenance.
The signed checksum manifest must be verified before
its hashes can be treated as authenticated release evidence.

These guarantees apply to the supplementary secure ZIP
and its evidence, not automatically to standard HACS
repository-based installation.

### Pull request build identity

Pull request workflows validate GitHub's synthetic
merge commit rather than the pull request head alone.

Build metadata records the actual checked-out commit.

External verification must use the independently
confirmed workflow checkout commit, not a commit
identifier obtained solely from the artifact itself.

Main-branch workflows bind release attestations
to the corresponding main-branch source commit.

## Dependency resolver bootstrap

The dependency lock generation workflow uses an
explicitly version-pinned and SHA-256-locked uv
distribution for Linux x86_64 GitHub-hosted runners.

The resolver version matches the version recorded
in the original validated dependency lock evidence.

The resolver wheel hash is included in the repository
lockfile integrity inventory.

This prevents silent resolver version drift.
The initial resolver hash is anchored in PyPI
distribution metadata, not independently verified
publisher provenance.

## Repository security governance

Repository protection settings must be inspected
before applying configuration changes.

Security controls should preserve existing protection
rules and avoid introducing circular CI dependencies.

Required status checks must run for every applicable
pull request. Path-filtered workflows and main-only
attestation jobs must not become unconditional
pull-request merge requirements.

Source distribution build dependencies in the Home
Assistant typing environment remain a separate trust
boundary until their build toolchains are locked.
