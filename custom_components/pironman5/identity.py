"""Identity policy for Pironman configuration entries."""

from pironman import normalize_mac

CONF_DEVICE_IDENTITY = "device_identity"


def identity_matches(
    expected: object,
    observed: object,
) -> bool:
    """Require a matching, valid identity."""
    expected_mac = normalize_mac(expected)
    observed_mac = normalize_mac(observed)

    return (
        expected_mac is not None
        and observed_mac == expected_mac
    )


def endpoint_matches(
    first_host: str,
    first_port: int,
    second_host: str,
    second_port: int,
) -> bool:
    """Compare configured endpoints without network lookups."""
    return (
        first_host.strip().casefold().rstrip(".")
        == second_host.strip().casefold().rstrip(".")
        and first_port == second_port
    )
