# Ultra and optional power/storage telemetry preview

Development only; not hardware validated or released.

- Recognize the explicit Ultra model and vendor legacy `ups` variant.
- Discover up to ten read-only PiPower 5 sensors, only when the device
  explicitly advertises `pipower5` and reports valid measurements.
- Convert mV/mA to V/A, expose battery percentage and reported power source,
  derive input/output W only from valid voltage/current pairs.
- Expose whole-disk temperature only for present, recognized storage devices
  with valid vendor readings. Missing data remains unavailable, not zero.
- Existing entity IDs are retained. Previously registered optional sensors
  remain discoverable if telemetry is temporarily unavailable.

The currently published SDK dependency remains pinned. The local power parser
is a temporary compatibility shim pending publication of the companion SDK
preview; API version metadata is prepared in the SDK, not polled here yet.
No new write actions or power controls.

Vendor references: [dashboard API](https://github.com/sunfounder/pm_dashboard/blob/v2/dashboard_api.md),
[official HA integration](https://github.com/sunfounder/home-assistant-addon),
[pm_auto](https://github.com/sunfounder/pm_auto).
Extended diagnostics from [pm_auto #31](https://github.com/sunfounder/pm_auto/pull/31)
are out of scope until upstream availability is verified.

Before release: full CI, test on real Ultra/PiPower 5 hardware and regress existing
Max/Pro Max devices; synchronize the SDK dependency and adapter.
