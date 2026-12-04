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
