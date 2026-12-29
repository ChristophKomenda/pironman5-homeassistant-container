"""Read-only synthetic HTTP hardware scenarios using the real SDK and HA coordinator."""

import asyncio
import tempfile
from unittest.mock import patch

from aiohttp import ClientSession, web
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.pironman5 import coordinator as co
from custom_components.pironman5.optional_metrics import optional_readings
from native_tests.test_runtime import make_entry


async def main():
    info = {"id": "pironman5-ultra", "peripherals": ["pipower5", "storage"]}
    raw = {
        "battery_percentage": 80,
        "battery_voltage": 7400,
        "battery_current": 500,
        "input_voltage": 5000,
        "input_current": 1000,
        "output_voltage": 5000,
        "output_current": 1200,
        "power_source": 0,
        "disk_/dev/nvme0n1_total": 1000,
        "disk_/dev/nvme0n1_percent": 30,
        "disk_/dev/nvme0n1_temperature": 41,
        "disk_/dev/nvme1n1_total": 2000,
        "disk_/dev/nvme1n1_percent": 20,
        "disk_/dev/nvme1n1_temperature": 45,
    }
    offline = False

    async def handler(request):
        endpoint = request.match_info["endpoint"]
        if endpoint == "get-data" and offline:
            return web.Response(status=503)
        payloads = {
            "get-device-info": info,
            "get-data": raw,
            "get-config": {"system": {}},
            "get-ips": {},
        }
        if endpoint not in payloads:
            return web.Response(status=404)
        return web.json_response({"status": True, "data": payloads[endpoint]})

    app = web.Application()
    app.router.add_get("/api/v1.0/{endpoint}", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = runner.addresses[0][1]
        with tempfile.TemporaryDirectory() as directory:
            hass = HomeAssistant(directory)
            entry = make_entry("simulation", "127.0.0.1", None)
            entry.data.pop("device_identity")
            async with ClientSession() as session:
                with patch.object(co, "async_get_clientsession", return_value=session):
                    device = co.PironmanCoordinator(hass, entry, "127.0.0.1", port)
                await device.async_get_device_info()
                assert device.model_key == "ultra"

                async def readings():
                    data = await device._async_update_data()
                    return optional_readings(
                        data,
                        ups=device.supports_explicit("pipower5"),
                        storage=device.storage_devices,
                    )

                values = await readings()
                assert values["power_source"] == "external"
                assert values["input_power"] == 5.0
                assert values["output_power"] == 6.0
                assert values["storage_nvme0n1_temperature"] == 41
                assert values["storage_nvme1n1_temperature"] == 45

                raw.update(power_source=1, battery_current=-500, battery_percentage=0)
                values = await readings()
                assert values["power_source"] == "battery"
                assert values["battery_current"] == -0.5
                assert values["battery_percentage"] == 0

                offline = True
                try:
                    await readings()
                except UpdateFailed:
                    pass
                else:
                    raise AssertionError("HTTP failure was not propagated")
                offline = False
                raw.update(power_source=0, battery_current=500)
                assert (await readings())["power_source"] == "external"

                raw.update(battery_voltage=-1, input_voltage="invalid")
                values = await readings()
                assert "battery_voltage" not in values
                assert "input_power" not in values

                info.update(id="pironman5-max", peripherals=["storage"])
                await device.async_get_device_info()
                assert device.model_key == "max"
                values = await readings()
                assert "power_source" not in values
                assert values["storage_nvme0n1_temperature"] == 41
    finally:
        await runner.cleanup()
    print("ALL SYNTHETIC HARDWARE CHECKS PASSED (not physical validation)")


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=60))
