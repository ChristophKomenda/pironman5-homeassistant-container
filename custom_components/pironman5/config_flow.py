"""Configuration and options flow for Pironman 5."""

import errno
import logging
import socket
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from pironman import (
    PironmanAPIError,
    PironmanClient,
    PironmanError,
    PironmanResponseError,
    PironmanTimeoutError,
)

from .const import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_SCAN_INTERVAL, DOMAIN
from .identity import (
    CONF_DEVICE_IDENTITY,
    endpoint_matches,
    identity_matches,
)
from .identity_migration import (
    IdentityMigrationError,
    async_migrate_identity,
)
from .models import AUTO, CONF_MODEL, MODEL_NAMES, resolve_model

if TYPE_CHECKING:
    import probatio as vol
else:
    import voluptuous as vol


_LOGGER = logging.getLogger(__name__)
CONF_SCAN_INTERVAL = "scan_interval"
CONF_IR_ENABLED = "ir_enabled"
CONF_IR_DEVICE_ID = "ir_device_id"

API_SETUP_LINKS = {
    "linux_setup_url": (
        "https://docs.sunfounder.com/projects/pironman5/en/latest/index.html"
    ),
    "haos_setup_url": ("https://github.com/sunfounder/home-assistant-addon"),
}


def connection_error_key(err: Exception) -> str:
    """Return actionable guidance without guessing API installation state."""
    cause = err.__cause__ or err

    if isinstance(err, (PironmanTimeoutError, TimeoutError)):
        return "connection_timeout"

    if isinstance(err, (PironmanResponseError, PironmanAPIError)):
        return "invalid_api_response"

    if isinstance(err, ValueError):
        return "invalid_connection_details"

    underlying = getattr(cause, "os_error", cause)

    if isinstance(underlying, socket.gaierror):
        return "dns_error"

    if getattr(underlying, "errno", None) == errno.ECONNREFUSED:
        return "connection_refused"

    return "cannot_connect"


async def validate_connection(
    hass: HomeAssistant, host: str, port: int
) -> dict[str, Any]:
    """Validate endpoint before saving settings."""
    host = host.strip()
    if not host or "/" in host or ":" in host or " " in host:
        raise ValueError("Invalid hostname or IPv4 address")
    session = async_get_clientsession(hass)
    client = PironmanClient(
        host,
        session,
        port=port,
        timeout=5,
    )
    info = await client.async_get_device_info()
    return info


async def read_device_identity(hass: HomeAssistant, host: str, port: int) -> str | None:
    """Retrieve optional API identity without guessing."""
    client = PironmanClient(
        host.strip(),
        async_get_clientsession(hass),
        port=port,
        timeout=5,
    )
    try:
        return await client.async_get_device_identity()
    except PironmanError:
        return None


class Pironman5ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                info = await validate_connection(
                    self.hass, user_input[CONF_HOST], user_input[CONF_PORT]
                )
                host = user_input[CONF_HOST].strip()
                port = user_input[CONF_PORT]

                identity = await read_device_identity(self.hass, host, port)

                if identity is not None:
                    await self.async_set_unique_id(identity)
                    self._abort_if_unique_id_configured()

                for entry in self._async_current_entries():
                    existing_host = entry.options.get(CONF_HOST, entry.data[CONF_HOST])
                    existing_port = entry.options.get(CONF_PORT, entry.data[CONF_PORT])

                    if endpoint_matches(host, port, existing_host, existing_port):
                        return self.async_abort(reason="already_configured")

                    existing_identity = entry.data.get(CONF_DEVICE_IDENTITY)

                    if existing_identity is None and identity is not None:
                        existing_identity = await read_device_identity(
                            self.hass, existing_host, existing_port
                        )

                    if identity_matches(identity, existing_identity):
                        return self.async_abort(reason="already_configured")

                user_input = {
                    **user_input,
                    CONF_HOST: host,
                }

                if identity is not None:
                    user_input[CONF_DEVICE_IDENTITY] = identity
                model, _ = resolve_model(info, user_input.get(CONF_MODEL, AUTO))
                return self.async_create_entry(
                    title=MODEL_NAMES[model]
                    if model
                    else info.get("name", "Pironman 5"),
                    data=user_input,
                )
            except (
                PironmanError,
                aiohttp.ClientError,
                TimeoutError,
                ValueError,
            ) as err:
                _LOGGER.debug("Pironman connection error: %s", err)
                errors["base"] = connection_error_key(err)
        previous = user_input or {}
        return self.async_show_form(
            step_id="user",
            description_placeholders=API_SETUP_LINKS,
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HOST,
                        default=previous.get(CONF_HOST, DEFAULT_HOST),
                    ): str,
                    vol.Required(
                        CONF_PORT,
                        default=previous.get(CONF_PORT, DEFAULT_PORT),
                    ): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
                    vol.Required(
                        CONF_MODEL,
                        default=previous.get(CONF_MODEL, AUTO),
                    ): vol.In([AUTO, *MODEL_NAMES]),
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Reconfigure an endpoint or confirm a legacy identity."""

        entry = self._get_reconfigure_entry()

        current_host = entry.options.get(CONF_HOST, entry.data[CONF_HOST])
        current_port = entry.options.get(CONF_PORT, entry.data[CONF_PORT])
        expected = entry.data.get(CONF_DEVICE_IDENTITY)

        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]

            try:
                await validate_connection(self.hass, host, port)

                observed = await read_device_identity(self.hass, host, port)

                if expected is not None:
                    if not identity_matches(expected, observed):
                        errors["base"] = "identity_mismatch"

                elif observed is None:
                    errors["base"] = "identity_unavailable"

                elif not endpoint_matches(current_host, current_port, host, port):
                    errors["base"] = "confirm_current_endpoint"

                elif not identity_matches(user_input.get("confirm_identity"), observed):
                    errors["base"] = "identity_confirmation_required"

                if not errors:
                    for other in self._async_current_entries():
                        if other.entry_id == entry.entry_id:
                            continue

                        other_host = other.options.get(CONF_HOST, other.data[CONF_HOST])
                        other_port = other.options.get(CONF_PORT, other.data[CONF_PORT])
                        other_identity = other.data.get(CONF_DEVICE_IDENTITY)

                        if other_identity is None:
                            other_identity = await read_device_identity(
                                self.hass, other_host, other_port
                            )

                        if endpoint_matches(
                            host, port, other_host, other_port
                        ) or identity_matches(observed, other_identity):
                            errors["base"] = "identity_conflict"
                            break

                if not errors:
                    options = dict(entry.options)
                    options.pop(CONF_HOST, None)
                    options.pop(CONF_PORT, None)

                    updates = {
                        CONF_HOST: host,
                        CONF_PORT: port,
                    }

                    has_update_listeners = bool(entry.update_listeners)

                    if expected is None:
                        async_migrate_identity(
                            self.hass,
                            entry,
                            observed,
                            data_updates=updates,
                            options=options,
                        )
                        changed = True
                    else:
                        changed = self.hass.config_entries.async_update_entry(
                            entry,
                            data={**entry.data, **updates},
                            options=options,
                        )

                    # Changed entries with update listeners already
                    # trigger a reload. Unloaded entries and unchanged
                    # reconfigurations need an explicit reload.
                    if not has_update_listeners or not changed:
                        self.hass.config_entries.async_schedule_reload(entry.entry_id)

                    return self.async_abort(reason="reconfigure_successful")

            except IdentityMigrationError:
                errors["base"] = "identity_conflict"

            except (
                PironmanError,
                aiohttp.ClientError,
                TimeoutError,
                ValueError,
            ):
                errors["base"] = "cannot_connect"

        fields = {
            vol.Required(CONF_HOST, default=current_host): str,
            vol.Required(CONF_PORT, default=current_port): vol.All(
                vol.Coerce(int),
                vol.Range(min=1, max=65535),
            ),
        }

        if expected is None:
            fields[vol.Required("confirm_identity")] = str

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(fields),
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry[Any],
    ) -> config_entries.OptionsFlow:
        return Pironman5OptionsFlow()


class Pironman5OptionsFlow(config_entries.OptionsFlow):
    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await validate_connection(
                    self.hass,
                    user_input[CONF_HOST],
                    user_input[CONF_PORT],
                )

                data = self.config_entry.data
                opts = self.config_entry.options

                old_host = opts.get(CONF_HOST, data[CONF_HOST])
                old_port = opts.get(CONF_PORT, data[CONF_PORT])

                new_host = user_input[CONF_HOST].strip()
                new_port = user_input[CONF_PORT]

                user_input[CONF_HOST] = new_host

                expected = data.get(CONF_DEVICE_IDENTITY)

                changed = not endpoint_matches(old_host, old_port, new_host, new_port)

                if changed:
                    errors["base"] = "use_reconfigure"

                elif expected is not None:
                    observed = await read_device_identity(self.hass, new_host, new_port)

                    if expected is None:
                        expected = await read_device_identity(
                            self.hass, old_host, old_port
                        )

                    if not identity_matches(expected, observed):
                        errors["base"] = "identity_mismatch"

                if not errors and user_input.get(CONF_IR_ENABLED):
                    ident = str(user_input.get(CONF_IR_DEVICE_ID, "")).strip()
                    if (
                        not ident
                        or len(ident) > 64
                        or any(ch.isspace() for ch in ident)
                    ):
                        errors["base"] = "invalid_ir_device_id"
                    else:
                        user_input[CONF_IR_DEVICE_ID] = ident
                if not errors:
                    return self.async_create_entry(title="", data=user_input)
            except (
                PironmanError,
                aiohttp.ClientError,
                TimeoutError,
                ValueError,
            ) as err:
                _LOGGER.debug("Pironman options connection error: %s", err)
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected Pironman options error")
                errors["base"] = "unknown"
        opts = self.config_entry.options
        data = self.config_entry.data
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_HOST,
                        default=opts.get(CONF_HOST, data.get(CONF_HOST, DEFAULT_HOST)),
                    ): str,
                    vol.Required(
                        CONF_PORT,
                        default=opts.get(CONF_PORT, data.get(CONF_PORT, DEFAULT_PORT)),
                    ): vol.All(vol.Coerce(int), vol.Range(min=1, max=65535)),
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        default=opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    ): vol.All(vol.Coerce(int), vol.Range(min=5, max=60)),
                    vol.Required(
                        CONF_MODEL,
                        default=opts.get(CONF_MODEL, data.get(CONF_MODEL, AUTO)),
                    ): vol.In([AUTO, *MODEL_NAMES]),
                    vol.Required(
                        CONF_IR_ENABLED, default=opts.get(CONF_IR_ENABLED, False)
                    ): bool,
                    vol.Required(
                        CONF_IR_DEVICE_ID,
                        default=opts.get(
                            CONF_IR_DEVICE_ID, data.get(CONF_HOST, "raspberrypi")
                        ),
                    ): str,
                }
            ),
            errors=errors,
        )
