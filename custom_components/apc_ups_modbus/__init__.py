"""APC Smart-UPS Modbus/TCP local integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_SCAN_INTERVAL, CONF_UNIT_ID, DEFAULT_PORT, DEFAULT_SCAN_INTERVAL, DEFAULT_UNIT_ID
from .coordinator import APCModbusCoordinator
from .modbus_client import APCModbusClient, ModbusError

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
]

type APCModbusConfigEntry = ConfigEntry[APCModbusCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: APCModbusConfigEntry) -> bool:
    """Set up APC Smart-UPS Modbus from a config entry."""
    client = APCModbusClient(
        host=entry.data[CONF_HOST],
        port=entry.data.get(CONF_PORT, DEFAULT_PORT),
        unit_id=entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID),
    )
    entry.async_on_unload(client.async_close)

    try:
        identity = await APCModbusCoordinator.async_read_identity(client)
    except ModbusError as err:
        raise ConfigEntryNotReady(f"Cannot connect to APC UPS at {client.host}: {err}") from err

    scan_interval = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    device_unique_id = entry.unique_id or identity.serial or f"{client.host}:{client.port}"
    coordinator = APCModbusCoordinator(
        hass=hass,
        client=client,
        name=entry.title,
        scan_interval=scan_interval,
        identity=identity,
        device_unique_id=device_unique_id,
    )
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(hass: HomeAssistant, entry: APCModbusConfigEntry) -> None:
    """Reload integration when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: APCModbusConfigEntry) -> bool:
    """Unload APC Smart-UPS Modbus config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        await entry.runtime_data.client.async_close()
    return unload_ok
