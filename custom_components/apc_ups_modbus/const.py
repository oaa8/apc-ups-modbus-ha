"""Constants and APC Application Note #176 / 990-9840B mappings."""

from __future__ import annotations

DOMAIN = "apc_ups_modbus"

CONF_UNIT_ID = "unit_id"
CONF_SCAN_INTERVAL = "scan_interval"

DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_SCAN_INTERVAL = 15
DEFAULT_TIMEOUT = 5.0
INTER_REQUEST_DELAY = 0.05

# APC 990-9840B status change cause codes (register 2)
STATUS_CHANGE_CAUSES: dict[int, str] = {
    0: "System Initialization",
    1: "High Input Voltage",
    2: "Low Input Voltage",
    3: "Distorted Input",
    4: "Rapid Input Voltage Change",
    5: "High Input Frequency",
    6: "Low Input Frequency",
    7: "Frequency/Phase Difference",
    8: "Acceptable Input",
    9: "Automatic Test",
    10: "Test Ended",
    11: "Local UI Command",
    12: "Protocol Command",
    13: "Low Battery Voltage",
    14: "General Error",
    15: "Power System Error",
    16: "Battery System Error",
    17: "Error Cleared",
    18: "Automatic Restart",
    19: "Distorted Inverter Output",
    20: "Inverter Output Acceptable",
    21: "EPO Interface",
    22: "Input Phase Delta Out of Range",
    23: "Input Neutral Not Connected",
    24: "ATS Transfer",
    25: "Configuration Change",
    26: "Alert Asserted",
    27: "Alert Cleared",
    28: "Plug Rating Exceeded",
    29: "Outlet Group State Change",
    30: "Failure Bypass Expired",
}

EFFICIENCY_STATUS_CODES: dict[int, str] = {
    -1: "Not Available",
    -2: "Load Too Low",
    -3: "Output Off",
    -4: "On Battery",
    -5: "In Bypass",
    -6: "Battery Charging",
    -7: "Poor AC Input",
    -8: "Battery Disconnected",
}

# APC 990-9840B write command registers (FC06 single-register scalar writes)
REG_BATTERY_TEST_CMD = 0x0605  # 1541: bit 0 = start battery self-test
REG_UI_CMD = 0x0607            # 1543: bit 0 (1) = short UI test, bit 2 (4) = mute, bit 3 (8) = unmute

# APC 990-9840B Input.InputStatus_BF (register 150)
INPUT_STATUS_BITS: tuple[tuple[int, str], ...] = (
    (1 << 2, "Voltage Too Low"),
    (1 << 3, "Voltage Too High"),
    (1 << 4, "Distorted"),
    (1 << 7, "Frequency Too Low"),
    (1 << 8, "Frequency Too High"),
    (1 << 9, "Freq/Phase Not Locked"),
    (1 << 10, "Phase Delta Out of Range"),
    (1 << 11, "Neutral Not Connected"),
    (1 << 5, "Boost"),
    (1 << 6, "Trim"),
    (1 << 1, "Pending Acceptable"),
    (1 << 0, "Acceptable"),
)

# APC 990-9840B GeneralError_BF (register 19)
GENERAL_ERROR_BITS: tuple[tuple[int, str], ...] = (
    (1 << 0, "Site Wiring"),
    (1 << 1, "EEPROM"),
    (1 << 2, "A/D Converter"),
    (1 << 3, "Logic Power Supply"),
    (1 << 4, "Internal Communication"),
    (1 << 5, "Front Panel Button"),
    (1 << 6, "Needs Factory Setup"),
    (1 << 7, "EPO Active"),
    (1 << 8, "Firmware Mismatch"),
    (1 << 9, "Oscillator"),
    (1 << 10, "Measurement Mismatch"),
    (1 << 11, "Subsystem"),
    (1 << 12, "Logic Power Supply Relay"),
    (1 << 13, "Network Warning"),
    (1 << 14, "Input Contact / Output Relay"),
    (1 << 15, "Air Filter Warning"),
)

# APC 990-9840B PowerSystemError_BF (register 20, uint32)
POWER_ERROR_BITS: tuple[tuple[int, str], ...] = (
    (1 << 0, "Output Overload"),
    (1 << 1, "Output Short Circuit"),
    (1 << 2, "Output Overvoltage"),
    (1 << 3, "Transformer DC Imbalance"),
    (1 << 4, "Overtemperature"),
    (1 << 5, "Backfeed Relay"),
    (1 << 6, "AVR Relay"),
    (1 << 7, "PFC Input Relay"),
    (1 << 8, "Output Relay"),
    (1 << 9, "Bypass Relay"),
    (1 << 10, "Fan"),
    (1 << 11, "PFC"),
    (1 << 12, "DC Bus Overvoltage"),
    (1 << 13, "Inverter"),
    (1 << 14, "Overcurrent"),
    (1 << 15, "Bypass PFC Relay"),
    (1 << 16, "Bus Soft Start"),
    (1 << 17, "Green Relay"),
    (1 << 18, "DC Output"),
    (1 << 19, "DC Bus Converter"),
    (1 << 20, "Sensor"),
)

# APC 990-9840B BatterySystemError_BF (register 22)
BATTERY_ERROR_BITS: tuple[tuple[int, str], ...] = (
    (1 << 0, "Disconnected"),
    (1 << 1, "Overvoltage"),
    (1 << 2, "Needs Replacement"),
    (1 << 3, "Overtemperature Critical"),
    (1 << 4, "Charger"),
    (1 << 5, "Temperature Sensor"),
    (1 << 6, "Bus Soft Start"),
    (1 << 7, "Overtemperature Warning"),
    (1 << 8, "General Error"),
    (1 << 9, "Communication"),
    (1 << 10, "Disconnected Frame"),
    (1 << 11, "Firmware Mismatch"),
    (1 << 12, "Voltage Sense"),
    (1 << 13, "Incompatible Pack"),
)
