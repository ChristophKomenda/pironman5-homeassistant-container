"""Regression tests for reconfigure reload scheduling."""

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

SOURCE = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "pironman5"
    / "config_flow.py"
)


def load_reload_block():
    """Extract the actual implementation from the config flow."""
    tree = ast.parse(SOURCE.read_text())

    function = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "async_step_reconfigure"
    )

    for node in ast.walk(function):
        if not isinstance(node, ast.If):
            continue

        for index, statement in enumerate(node.body):
            if not isinstance(statement, ast.Assign):
                continue

            if not any(
                isinstance(target, ast.Name) and target.id == "has_update_listeners"
                for target in statement.targets
            ):
                continue

            body = node.body[index:]

            module = ast.Module(
                body=body,
                type_ignores=[],
            )

            # Preserve flow completion as an observable result.
            for item in ast.walk(module):
                if isinstance(item, ast.Return):
                    item.__class__ = ast.Expr

            ast.fix_missing_locations(module)

            return compile(
                module,
                str(SOURCE),
                "exec",
            )

    raise AssertionError("Reload block not found")


@pytest.mark.parametrize(
    "legacy,listeners,changed,explicit_reload",
    [
        (True, True, True, False),
        (True, False, True, True),
        (False, True, True, False),
        (False, False, True, True),
        (False, True, False, True),
        (False, False, False, True),
    ],
)
def test_reconfigure_reload(
    legacy,
    listeners,
    changed,
    explicit_reload,
):
    """Schedule exactly the required explicit reload."""

    manager = Mock()
    manager.async_update_entry.return_value = changed

    hass = SimpleNamespace(config_entries=manager)

    entry = SimpleNamespace(
        entry_id="test-entry",
        update_listeners=[Mock()] if listeners else [],
        data={"host": "192.0.2.10", "port": 34001},
    )

    flow = Mock()
    flow.hass = hass

    migrate_identity = Mock()

    namespace = {
        "self": flow,
        "entry": entry,
        "expected": None if legacy else "00:11:22:33:44:55",
        "observed": "00:11:22:33:44:55",
        "updates": {"host": "192.0.2.10", "port": 34001},
        "options": {},
        "async_migrate_identity": migrate_identity,
    }

    # Execute trusted local project source in an isolated test scope.
    exec(load_reload_block(), namespace)  # noqa: S102

    if legacy:
        migrate_identity.assert_called_once()
        manager.async_update_entry.assert_not_called()
    else:
        migrate_identity.assert_not_called()
        manager.async_update_entry.assert_called_once()

    if explicit_reload:
        manager.async_schedule_reload.assert_called_once_with("test-entry")
    else:
        manager.async_schedule_reload.assert_not_called()

    flow.async_abort.assert_called_once_with(reason="reconfigure_successful")
