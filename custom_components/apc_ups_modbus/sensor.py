"""Sensor platform for APC Smart-UPS Modbus."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfApparentPower,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import APCModbusConfigEntry
from .coordinator import APCModbusCoordinator


@dataclass(frozen=True, kw_only=True)
class APCSensorDescription(SensorEntityDescription):
    """Describe an APC UPS sensor."""

    attrs_key: str | None = None


SENSORS: tuple[APCSensorDescription, ...] = (
    APCSensorDescription(
        key="status",
        name="Status",
        icon="mdi:battery-charging-100",
    ),
    APCSensorDescription(
        key="battery_charge",
        name="Battery Charge",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="battery_runtime",
        name="Battery Runtime",
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        suggested_unit_of_measurement=UnitOfTime.MINUTES,
        suggested_display_precision=0,
    ),
    APCSensorDescription(
        key="output_power",
        name="Output Power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_load",
        name="Output Load",
        icon="mdi:gauge",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_voltage",
        name="Output Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_current",
        name="Output Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        suggested_display_precision=2,
    ),
    APCSensorDescription(
        key="input_voltage",
        name="Input Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="battery_voltage",
        name="Battery Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
    ),
    APCSensorDescription(
        key="battery_temperature",
        name="Battery Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_energy",
        name="Output Energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        suggested_display_precision=3,
    ),
    APCSensorDescription(
        key="output_apparent_power",
        name="Output Apparent Power",
        device_class=SensorDeviceClass.APPARENT_POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfApparentPower.VOLT_AMPERE,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_power_factor",
        name="Output Power Factor",
        device_class=SensorDeviceClass.POWER_FACTOR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
    ),
    # Diagnostic sensors
    APCSensorDescription(
        key="input_status",
        name="Input Power Quality",
        icon="mdi:transmission-tower",
        entity_category=EntityCategory.DIAGNOSTIC,
        attrs_key="input_status_attrs",
    ),
    APCSensorDescription(
        key="efficiency",
        name="Efficiency",
        icon="mdi:leaf",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="output_apparent_load",
        name="Output Apparent Load",
        icon="mdi:gauge",
        entity_category=EntityCategory.DIAGNOSTIC,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        suggested_display_precision=1,
    ),
    APCSensorDescription(
        key="status_change_cause",
        name="Last Status Change Cause",
        icon="mdi:information-outline",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    APCSensorDescription(
        key="battery_self_test_status",
        name="Battery Self-Test Status",
        icon="mdi:battery-check",
        entity_category=EntityCategory.DIAGNOSTIC,
        attrs_key="battery_self_test_attrs",
    ),
    APCSensorDescription(
        key="battery_replacement_date",
        name="Battery Replacement Date",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    APCSensorDescription(
        key="battery_install_date",
        name="Battery Install Date",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    APCSensorDescription(
        key="manufacture_date",
        name="Manufacture Date",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
    APCSensorDescription(
        key="battery_sku",
        name="Battery Pack SKU",
        icon="mdi:barcode",
        entity_category=EntityCategory.DIAGNOSTIC,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: APCModbusConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up APC Smart-UPS sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        APCUpsSensor(coordinator, entry, desc) for desc in SENSORS
    )


class APCUpsSensor(CoordinatorEntity[APCModbusCoordinator], SensorEntity):
    """Representation of an APC Smart-UPS sensor."""

    entity_description: APCSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: APCModbusCoordinator,
        entry: APCModbusConfigEntry,
        description: APCSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_device_info = coordinator.device_info
        self._attr_unique_id = f"{entry.unique_id or entry.entry_id}_{description.key}"

    @property
    def native_value(self) -> Any:
        return self.coordinator.data.get(self.entity_description.key)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_key:
            return self.coordinator.data.get(self.entity_description.attrs_key)
        if self.entity_description.key == "efficiency":
            return {"status": self.coordinator.data.get("efficiency_status")}
        return None
