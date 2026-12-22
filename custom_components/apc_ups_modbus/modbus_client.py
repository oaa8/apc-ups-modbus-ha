"""Zero-dependency asyncio Modbus/TCP client serialized for 1-socket APC SmartConnect ports."""

from __future__ import annotations

import asyncio
import struct

from .const import DEFAULT_TIMEOUT, INTER_REQUEST_DELAY

MODBUS_EXCEPTIONS: dict[int, str] = {
    1: "Illegal Function",
    2: "Illegal Data Address",
    3: "Illegal Data Value",
    4: "Device Failure (check if UPS is in Read-Only mode)",
}


class ModbusError(Exception):
    """Base error for Modbus/TCP communication."""


class ModbusProtocolError(ModbusError):
    """UPS returned a Modbus exception code."""

    def __init__(self, code: int) -> None:
        self.code = code
        desc = MODBUS_EXCEPTIONS.get(code, f"Exception code {code}")
        super().__init__(f"Modbus exception {code}: {desc}")


class APCModbusClient:
    """Persistent single-socket Modbus/TCP client (FC03 read / FC06 write)."""

    def __init__(
        self,
        host: str,
        port: int = 502,
        unit_id: int = 1,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self._lock = asyncio.Lock()
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._tx_id = 0

    async def async_close(self) -> None:
        """Close the active TCP connection."""
        async with self._lock:
            await self._close_unlocked()

    async def _close_unlocked(self) -> None:
        writer = self._writer
        self._reader = None
        self._writer = None
        if writer is not None:
            writer.close()
            try:
                await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
            except Exception:  # noqa: BLE001
                pass

    async def _ensure_connected(self) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        if self._reader is not None and self._writer is not None and not self._writer.is_closing():
            return self._reader, self._writer
        await self._close_unlocked()
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port),
                timeout=self.timeout,
            )
        except (OSError, TimeoutError) as err:
            raise ModbusError(f"Cannot connect to {self.host}:{self.port}: {err}") from err
        self._reader = reader
        self._writer = writer
        return reader, writer

    async def _transact(self, pdu: bytes, expected_fc: int, *, retry: bool = True) -> bytes:
        async with self._lock:
            last_err: Exception | None = None
            attempts = 2 if retry else 1
            for attempt in range(attempts):
                try:
                    reader, writer = await self._ensure_connected()
                    self._tx_id = (self._tx_id % 0xFFFF) + 1
                    tx_id = self._tx_id
                    mbap = struct.pack(">HHHB", tx_id, 0, len(pdu) + 1, self.unit_id)
                    writer.write(mbap + pdu)
                    await asyncio.wait_for(writer.drain(), timeout=self.timeout)

                    hdr = await asyncio.wait_for(reader.readexactly(7), timeout=self.timeout)
                    rx_tx_id, rx_proto, rx_len, rx_unit = struct.unpack(">HHHB", hdr)
                    if (
                        rx_tx_id != tx_id
                        or rx_proto != 0
                        or rx_len < 3
                        or rx_len > 254
                        or rx_unit != self.unit_id
                    ):
                        raise ModbusError(
                            f"Invalid Modbus TCP header (tx={rx_tx_id}, proto={rx_proto}, len={rx_len}, unit={rx_unit})"
                        )
                    body = await asyncio.wait_for(
                        reader.readexactly(rx_len - 1),
                        timeout=self.timeout,
                    )
                    if INTER_REQUEST_DELAY > 0:
                        await asyncio.sleep(INTER_REQUEST_DELAY)
                    if body[0] == (expected_fc | 0x80):
                        if rx_len != 3 or len(body) != 2:
                            raise ModbusError(f"Invalid Modbus exception frame length {rx_len}")
                        raise ModbusProtocolError(body[1])
                    if body[0] != expected_fc:
                        raise ModbusError(
                            f"Unexpected function code 0x{body[0]:02x} (expected 0x{expected_fc:02x})"
                        )
                    return body
                except asyncio.CancelledError:
                    await self._close_unlocked()
                    raise
                except ModbusProtocolError:
                    raise
                except (OSError, TimeoutError, asyncio.IncompleteReadError, ModbusError) as err:
                    last_err = err
                    await self._close_unlocked()
                    if attempt + 1 < attempts:
                        await asyncio.sleep(0.2)
            raise ModbusError(f"Modbus request failed: {last_err}") from last_err

    async def read_holding(self, address: int, count: int) -> tuple[int, ...]:
        """Read `count` 16-bit holding registers starting at `address` (FC 0x03)."""
        pdu = struct.pack(">BHH", 0x03, address, count)
        body = await self._transact(pdu, expected_fc=0x03, retry=True)
        byte_count = body[1]
        if byte_count != count * 2 or len(body) != 2 + byte_count:
            raise ModbusError(f"Unexpected register byte count {byte_count} for count={count}")
        return struct.unpack(f">{count}H", body[2 : 2 + byte_count])

    async def read_string(self, address: int, count: int) -> str | None:
        """Read an ASCII string across `count` holding registers."""
        try:
            regs = await self.read_holding(address, count)
        except ModbusError:
            return None
        raw = b"".join(struct.pack(">H", r) for r in regs)
        text = raw.decode("ascii", errors="ignore").strip("\x00 ").strip()
        return text or None

    async def write_single_register(self, address: int, value: int) -> None:
        """Write one 16-bit holding register using FC 0x06 (never auto-replayed) and verify echo."""
        pdu = struct.pack(">BHH", 0x06, address, value & 0xFFFF)
        body = await self._transact(pdu, expected_fc=0x06, retry=False)
        if len(body) != 5:
            raise ModbusError(f"Unexpected FC06 response length {len(body)}")
        echo_addr, echo_val = struct.unpack(">HH", body[1:5])
        if echo_addr != address or echo_val != (value & 0xFFFF):
            raise ModbusError(
                f"FC06 write mismatch (expected {address}={value}, got {echo_addr}={echo_val})"
            )
