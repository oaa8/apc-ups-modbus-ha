"""DataUpdateCoordinator for APC Smart-UPS Modbus/TCP."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    BATTERY_ERROR_BITS,
    DOMAIN,
    EFFICIENCY_STATUS_CODES,
    GENERAL_ERROR_BITS,
    INPUT_STATUS_BITS,
    POWER_ERROR_BITS,
    STATUS_CHANGE_CAUSES,
)
from .modbus_client import APCModbusClient, ModbusError, ModbusProtocolError

_LOGGER = logging.getLogger(__name__)

_BATTERY_DATE_EPOCH = date(2000, 1, 1)


def _u32(hi: int, lo: int) -> int:
    return (hi << 16) | lo


def _s16(val: int) -> int:
    return val - 0x10000 if val >= 0x8000 else val


def _decode_days(days: int) -> date | None:
    return _BATTERY_DATE_EPOCH + timedelta(days=days) if days not in (0, 65535) else None


def _decode_bits(mask_val: int, table: tuple[tuple[int, str], ...]) -> list[str]:
    return [label for bit, label in table if mask_val & bit]


@dataclass(frozen=True)
class UPSIdentity:
    """Static UPS identity read once at setup."""

    model: str
    sku: str | None
    serial: str | None
    fw_version: str | None
    rated_va: int
    rated_w: int
    battery_sku: str | None = None
    manufacture_date: date | None = None
    battery_install_date: date | None = None


class APCModbusCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Polls an APC Smart-UPS over Modbus/TCP and decodes APC 990-9840B registers."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: APCModbusClient,
        name: str,
        scan_interval: int,
        identity: UPSIdentity,
        device_unique_id: str,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{client.host}",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client
        self.identity = identity
        self._status_block_supported: bool | None = None
        self._meas_block_supported: bool | None = None

        self.device_info = DeviceInfo(
            identifiers={(DOMAIN, device_unique_id)},
            name=name,
            manufacturer="APC by Schneider Electric",
            model=identity.model,
            model_id=identity.sku,
            sw_version=identity.fw_version,
            serial_number=identity.serial,
        )

    @staticmethod
    async def async_read_identity(client: APCModbusClient) -> UPSIdentity:
        """Read static model, SKU, serial, firmware, and rated power from the UPS."""
        # Verify Modbus connectivity via StateOfCharge (reg 130) first
        await client.read_holding(130, 1)

        fw = await client.read_string(516, 8)
        model = await client.read_string(532, 16) or "APC Smart-UPS"
        sku = await client.read_string(548, 16)
        serial = await client.read_string(564, 8)
        battery_sku = await client.read_string(572, 8)

        rated_va = 2200
        rated_w = 1950
        try:
            va_w = await client.read_holding(588, 2)
            if va_w[0] > 0:
                rated_va = va_w[0]
            if va_w[1] > 0:
                rated_w = va_w[1]
        except ModbusError:
            pass

        manufacture_date: date | None = None
        try:
            mfg = await client.read_holding(591, 1)
            manufacture_date = _decode_days(mfg[0])
        except ModbusError:
            pass

        battery_install_date: date | None = None
        try:
            inst = await client.read_holding(595, 1)
            battery_install_date = _decode_days(inst[0])
        except ModbusError:
            pass

        return UPSIdentity(
            model=model,
            sku=sku,
            serial=serial,
            fw_version=fw,
            rated_va=rated_va,
            rated_w=rated_w,
            battery_sku=battery_sku,
            manufacture_date=manufacture_date,
            battery_install_date=battery_install_date,
        )

    async def _read_status_regs(self) -> dict[int, tuple[int, ...]]:
        if self._status_block_supported is not False:
            try:
                blk = await self.client.read_holding(0, 27)
                self._status_block_supported = True
                return {
                    0: (blk[0], blk[1]),
                    2: (blk[2],),
                    3: (blk[3], blk[4]),
                    6: (blk[6], blk[7]),
                    18: (blk[18],),
                    19: (blk[19],),
                    20: (blk[20], blk[21]),
                    22: (blk[22],),
                    23: (blk[23],),
                    25: (blk[25],),
                    26: (blk[26],),
                }
            except ModbusProtocolError:
                self._status_block_supported = False

        # Fallback: exact APC register boundaries
        out: dict[int, tuple[int, ...]] = {}
        for addr, cnt in (
            (0, 2),
            (2, 1),
            (3, 2),
            (6, 2),
            (18, 1),
            (19, 1),
            (20, 2),
            (22, 1),
            (23, 1),
            (25, 1),
            (26, 1),
        ):
            out[addr] = await self.client.read_holding(addr, cnt)
        return out

    async def _read_measurement_regs(self) -> dict[int, tuple[int, ...]]:
        if self._meas_block_supported is not False:
            try:
                blk = await self.client.read_holding(128, 27)
                self._meas_block_supported = True
                return {
                    128: (blk[0], blk[1]),
                    130: (blk[2],),
                    131: (blk[3],),
                    133: (blk[5],),
                    135: (blk[7],),
                    136: (blk[8],),
                    138: (blk[10],),
                    140: (blk[12],),
                    142: (blk[14],),
                    145: (blk[17], blk[18]),
                    150: (blk[22],),
                    151: (blk[23],),
                    154: (blk[26],),
                }
            except ModbusProtocolError:
                self._meas_block_supported = False

        out: dict[int, tuple[int, ...]] = {}
        for addr, cnt in (
            (128, 2),
            (130, 1),
            (131, 1),
            (133, 1),
            (135, 1),
            (136, 1),
            (138, 1),
            (140, 1),
            (142, 1),
            (145, 2),
            (150, 1),
            (151, 1),
            (154, 1),
        ):
            out[addr] = await self.client.read_holding(addr, cnt)
        return out

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            st = await self._read_status_regs()
            ms = await self._read_measurement_regs()
        except ModbusError as err:
            raise UpdateFailed(f"Error polling APC UPS at {self.client.host}: {err}") from err

        status_bf = _u32(*st[0])
        cause_code = st[2][0]
        mog_bf = _u32(*st[3])
        sog0_bf = _u32(*st[6])
        simple_sig_bf = st[18][0]
        gen_err_bf = st[19][0]
        pwr_err_bf = _u32(*st[20])
        bat_err_bf = st[22][0]
        test_bf = st[23][0]
        bat_life_bf = st[25][0]
        ui_bf = st[26][0]

        if status_bf & 16:
            status_text = "Output Off"
        elif status_bf & 4:
            status_text = "On Battery"
        elif status_bf & 8:
            status_text = "Bypass"
        elif status_bf & 2:
            status_text = "Online"
        else:
            status_text = f"Unknown ({status_bf})"

        # Self-test status + attributes
        if test_bf & 2:
            test_text = "In Progress"
        elif test_bf & 1:
            test_text = "Pending"
        elif test_bf & 8:
            test_text = "Failed"
        elif test_bf & 16:
            test_text = "Refused"
        elif test_bf & 32:
            test_text = "Aborted"
        elif test_bf & 4:
            test_text = "Passed"
        else:
            test_text = "No Result"

        if test_bf & 64:
            test_source = "Protocol"
        elif test_bf & 128:
            test_source = "Local UI"
        elif test_bf & 256:
            test_source = "Internal"
        else:
            test_source = "Unknown"

        test_mods: list[str] = []
        if test_bf & 512:
            test_mods.append("Invalid Operating State")
        if test_bf & 1024:
            test_mods.append("Internal Fault")
        if test_bf & 2048:
            test_mods.append("Unacceptable Battery Charge")

        # Measurements
        runtime_s = _u32(*ms[128])
        battery_charge = round(ms[130][0] / 512.0, 1)
        battery_voltage = round(_s16(ms[131][0]) / 32.0, 2)

        repl_days = ms[133][0]
        battery_repl_date = _decode_days(repl_days)

        battery_temp_c = round(_s16(ms[135][0]) / 128.0, 1)
        load_pct_raw = ms[136][0] / 256.0
        output_load_pct = round(load_pct_raw, 1)
        output_power_w = round(load_pct_raw * (self.identity.rated_w / 100.0), 1)
        apparent_pct_raw = ms[138][0] / 256.0
        output_apparent_pct = round(apparent_pct_raw, 1)
        output_apparent_va = round(apparent_pct_raw * (self.identity.rated_va / 100.0), 1)
        output_power_factor: float | None = (
            round(min(output_power_w / output_apparent_va, 1.0), 2)
            if output_apparent_va > 0
            else None
        )
        output_current_a = round(ms[140][0] / 32.0, 2)
        output_voltage_v = round(ms[142][0] / 64.0, 1)
        output_energy_kwh = round(_u32(*ms[145]) / 1000.0, 3)

        input_status_bf = ms[150][0]
        input_flags = _decode_bits(input_status_bf, INPUT_STATUS_BITS)
        input_status_text = input_flags[0] if input_flags else "Unknown"

        in_v_raw = ms[151][0]
        input_voltage_v = None if in_v_raw == 0xFFFF else round(in_v_raw / 64.0, 1)

        eff_raw = _s16(ms[154][0])
        if eff_raw >= 0:
            efficiency_pct: float | None = round(eff_raw / 128.0, 1)
            efficiency_status = "Available"
        else:
            efficiency_pct = None
            efficiency_status = EFFICIENCY_STATUS_CODES.get(eff_raw, f"Code {eff_raw}")

        gen_errors = _decode_bits(gen_err_bf, GENERAL_ERROR_BITS)
        pwr_errors = _decode_bits(pwr_err_bf, POWER_ERROR_BITS)
        bat_errors = _decode_bits(bat_err_bf, BATTERY_ERROR_BITS)

        return {
            "status": status_text,
            "status_change_cause": STATUS_CHANGE_CAUSES.get(cause_code, f"Code {cause_code}"),
            "battery_charge": battery_charge,
            "battery_runtime": runtime_s,
            "battery_voltage": battery_voltage,
            "battery_temperature": battery_temp_c,
            "battery_replacement_date": battery_repl_date,
            "battery_install_date": self.identity.battery_install_date,
            "manufacture_date": self.identity.manufacture_date,
            "battery_sku": self.identity.battery_sku,
            "output_load": output_load_pct,
            "output_power": output_power_w,
            "output_apparent_load": output_apparent_pct,
            "output_apparent_power": output_apparent_va,
            "output_power_factor": output_power_factor,
            "output_current": output_current_a,
            "output_voltage": output_voltage_v,
            "output_energy": output_energy_kwh,
            "input_voltage": input_voltage_v,
            "input_status": input_status_text,
            "input_status_attrs": {
                "flags": input_flags,
                "powering_load": bool(input_status_bf & (1 << 15)),
            },
            "efficiency": efficiency_pct,
            "efficiency_status": efficiency_status,
            "battery_self_test_status": test_text,
            "battery_self_test_attrs": {
                "initiated_by": test_source,
                "modifier": ", ".join(test_mods) if test_mods else "None",
            },
            "fault_attrs": {
                "fault_state": bool(status_bf & 0x8000),
                "general_errors": gen_errors,
                "power_errors": pwr_errors,
                "battery_errors": bat_errors,
            },
            # Binary states
            "online": bool(status_bf & 2),
            "on_battery": bool(status_bf & 4),
            "on_bypass": bool(status_bf & 8),
            "input_bad": bool(status_bf & 64),
            "overload": bool(status_bf & (1 << 21)),
            "fault": bool((status_bf & 0x8020) or gen_err_bf or pwr_err_bf or bat_err_bf),
            "shutdown_imminent": bool(simple_sig_bf & 2),
            "battery_needs_replacement": bool((bat_err_bf & 4) or (bat_life_bf & 4)),
            "battery_lifetime_near_end": bool(bat_life_bf & 34),
            "alarm_muted": bool(ui_bf & 4),
            "main_outlet_group_on": bool(mog_bf & 1),
            "switched_outlet_group_1_on": bool(sog0_bf & 1),
            "test_in_progress": bool((test_bf & 3) or (status_bf & 0x80)),
        }
