# Quality assurance

This project follows a project-managed quality process
informed by Home Assistant Core development practices.

## Automated checks

- HACS compatibility and Hassfest validation.
- Python regression tests.
- Native Home Assistant registry and runtime checks.
- Dependency vulnerability auditing.
- Manifest and SDK dependency validation.

## Quality evidence

GitHub Actions provides machine-readable validation evidence.

Coverage measurements must state their test scope.
Isolated regression coverage must not be presented
as total native Home Assistant runtime coverage.

## Quality scale

This project is a custom integration.
Its engineering practices do not imply an official
Home Assistant Core quality-scale certification.

## Release policy

Failed checks must be investigated before release.
Exceptions require a documented technical rationale.
Production hardware validation is separate from CI.
