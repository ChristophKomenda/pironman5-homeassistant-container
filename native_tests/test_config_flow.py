"""Native validation of the Pironman configuration schema."""

import asyncio
import sys

sys.path.insert(0, "/workspace")

from custom_components.pironman5.config_flow import (
    Pironman5ConfigFlow,
    Pironman5OptionsFlow,
)


async def main():
    flow = Pironman5ConfigFlow()
    result = await flow.async_step_user()

    assert result["type"] == "form"
    assert result["step_id"] == "user"

    schema = result["data_schema"]

    validated = schema(
        {
            "host": "192.0.2.10",
            "port": 34001,
            "model": "auto",
        }
    )

    assert validated["port"] == 34001

    try:
        schema(
            {
                "host": "192.0.2.10",
                "port": 65536,
                "model": "auto",
            }
        )
    except ValueError:
        pass
    except Exception as err:
        if not type(err).__module__.startswith(("voluptuous", "probatio")):
            raise
    else:
        raise AssertionError("Invalid port accepted")

    assert Pironman5OptionsFlow is not None

    print("PASS: Config flow form creation")
    print("PASS: Valid endpoint schema")
    print("PASS: Invalid port rejected")
    print("PASS: Options flow import")
    print("ALL NATIVE CONFIG FLOW CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
