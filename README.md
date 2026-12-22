# APC Smart-UPS Modbus (Home Assistant Custom Integration)

Zero-dependency local Modbus/TCP integration for APC Smart-UPS SmartConnect units (tested on `SRTL2K2RM1UC`, `ID=1035`, firmware `UPS 05.0`).

## Features
- **Zero external dependencies:** Pure Python `asyncio` Modbus/TCP (`FC03` reads / `FC06` single-register writes)—immune to `pymodbus` API changes.
- **Single-socket safe:** APC SmartConnect ports accept only one simultaneous TCP client; all reads and writes are serialized over one persistent socket with automatic reconnect and cancellation cleanup.
- **Native Home Assistant Device:** Auto-reads model, SKU, firmware, serial number, rated VA/W, manufacture date, battery install date, and battery pack SKU.
- **Full APC 990-9840B telemetry:** Status, battery charge/runtime/voltage/temp/replacement date, output load/power/apparent power (VA)/power factor/current/voltage/cumulative kWh, input voltage & power quality, efficiency, self-test status (with source/modifier attributes), outlet group status, and decoded active fault attributes.
- **Safe Read-Write buttons:** Locate (LED & Beeper Test), Mute Alarm, Cancel Alarm Mute, and Start Battery Self-Test (verified fresh Online/no-fault guard; never auto-retried).

## UPS Setup (Front-Panel LCD)
1. **Configuration → Menu Type → Advanced**
2. **Configuration → Communication → Modbus TCP Protocol** → `Read-Only` (monitoring only) or `Read-Write` (enables buttons)
3. **Configuration → Communication → Modbus Master IP Address** → set to your Home Assistant IP (recommended; Modbus/TCP has no password)
4. Port is fixed at `502`, Unit ID `1`.

## Installation via HACS
1. Open **HACS → ⋮ → Custom repositories**.
2. Add `https://github.com/oaa8/apc-ups-modbus-ha` as category **Integration**.
3. Download **APC Smart-UPS Modbus** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → APC Smart-UPS Modbus**.
