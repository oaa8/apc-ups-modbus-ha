"""Binary sensor platform for APC Smart-UPS Modbus."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import APCModbusConfigEntry
from .coordinator import APCModbusCoordinator


@dataclass(frozen=True, kw_only=True)
class APCBinarySensorDescription(BinarySensorEntityDescription):
    """Describe an APC UPS binary sensor."""

    attrs_key: str | None = None


BINARY_SENSORS: tuple[APCBinarySensorDescription, ...] = (
    APCBinarySensorDescription(
        key="online",
        name="Online",
        device_class=BinarySensorDeviceClass.POWER,
    ),
    APCBinarySensorDescription(
        key="on_battery",
        name="On Battery",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="on_bypass",
        name="On Bypass",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="input_bad",
        name="Input Bad",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="overload",
        name="Overload",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="fault",
        name="Fault",
        device_class=BinarySensorDeviceClass.PROBLEM,
        attrs_key="fault_attrs",
    ),
    APCBinarySensorDescription(
        key="shutdown_imminent",
        name="Shutdown Imminent",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="battery_needs_replacement",
        name="Battery Needs Replacement",
        device_class=BinarySensorDeviceClass.PROBLEM,
    ),
    APCBinarySensorDescription(
        key="switched_outlet_group_1_on",
        name="Switched Outlet Group 1",
        device_class=BinarySensorDeviceClass.POWER,
    ),
    # Diagnostic binary sensors
    APCBinarySensorDescription(
        key="battery_lifetime_near_end",
        name="Battery Lifetime Near End",
        device_class=BinarySensorDeviceClass.PROBLEM,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    APCBinarySensorDescription(
        key="alarm_muted",
        name="Alarm Muted",
        icon="mdi:volume-off",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: APCModbusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up APC Smart-UPS binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        APCUpsBinarySensor(coordinator, entry, desc) for desc in BINARY_SENSORS
    )


class APCUpsBinarySensor(CoordinatorEntity[APCModbusCoordinator], BinarySensorEntity):
    """Representation of an APC Smart-UPS binary sensor."""

    entity_description: APCBinarySensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APCModbusCoordinator,
        entry: APCModbusConfigEntry,
        description: APCBinarySensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_device_info = coordinator.device_info
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{description.key}"

    @property
    def is_on(self) -> bool | None:
        val = self.coordinator.data.get(self.entity_description.key)
        return None if val is None else bool(val)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_key:
            return self.coordinator.data.get(self.entity_description.attrs_key)
        return None
