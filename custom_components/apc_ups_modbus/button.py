"""Control button platform for APC Smart-UPS Modbus (requires Read-Write mode on UPS LCD)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import APCModbusConfigEntry
from .const import REG_BATTERY_TEST_CMD, REG_UI_CMD
from .coordinator import APCModbusCoordinator
from .modbus_client import ModbusError


@dataclass(frozen=True, kw_only=True)
class APCButtonDescription(ButtonEntityDescription):
    """Describe an APC UPS write button."""

    register: int
    value: int
    require_online_idle: bool = False


BUTTONS: tuple[APCButtonDescription, ...] = (
    APCButtonDescription(
        key="locate_test",
        name="Locate (LED & Beeper Test)",
        icon="mdi:led-on",
        register=REG_UI_CMD,
        value=1,
    ),
    APCButtonDescription(
        key="mute_alarm",
        name="Mute Alarm",
        icon="mdi:volume-off",
        register=REG_UI_CMD,
        value=4,
    ),
    APCButtonDescription(
        key="unmute_alarm",
        name="Cancel Alarm Mute",
        icon="mdi:volume-high",
        register=REG_UI_CMD,
        value=8,
    ),
    APCButtonDescription(
        key="battery_self_test",
        name="Start Battery Self-Test",
        icon="mdi:battery-check",
        register=REG_BATTERY_TEST_CMD,
        value=1,
        require_online_idle=True,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: APCModbusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up APC Smart-UPS control buttons."""
    coordinator = entry.runtime_data
    async_add_entities(
        APCUpsButton(coordinator, entry, desc) for desc in BUTTONS
    )


class APCUpsButton(CoordinatorEntity[APCModbusCoordinator], ButtonEntity):
    """Safe one-shot FC06 command button for APC Smart-UPS."""

    entity_description: APCButtonDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APCModbusCoordinator,
        entry: APCModbusConfigEntry,
        description: APCButtonDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_device_info = coordinator.device_info
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{description.key}"

    async def async_press(self) -> None:
        """Send FC06 write command and refresh UPS state."""
        if self.entity_description.require_online_idle:
            await self.coordinator.async_refresh()
            if not self.coordinator.last_update_success:
                raise HomeAssistantError(
                    "Refusing battery self-test: could not confirm fresh UPS status."
                )
            data = self.coordinator.data or {}
            if not data.get("online") or data.get("fault") or data.get("test_in_progress"):
                raise HomeAssistantError(
                    "Refusing battery self-test: UPS must be Online with no active fault or running test."
                )

        try:
            await self.coordinator.client.write_single_register(
                self.entity_description.register,
                self.entity_description.value,
            )
        except ModbusError as err:
            raise HomeAssistantError(f"APC UPS command rejected or failed: {err}") from err

        await self.coordinator.async_request_refresh()
