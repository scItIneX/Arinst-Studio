"""Real serial driver for Arinst SSA-TG / SSA-TG LC R2 (Protocol Rev. 4)."""

from __future__ import annotations

import platform
import time
import numpy as np
import serial
from serial.tools import list_ports

from arinst_studio.device.base import AnalyzerDevice, ScanConfig, ScanFrame


class ProtocolError(RuntimeError):
    """Raised when the device returns malformed or incomplete protocol data."""


def filter_serial_ports(devices: list[str], system_name: str | None = None) -> list[str]:
    """Filter serial port device names; on macOS prefer /dev/cu.* and drop duplicate /dev/tty.*."""
    sys_name = system_name or platform.system()
    if sys_name != "Darwin":
        return list(devices)

    cu_ports = {d[len("/dev/cu."):] for d in devices if d.startswith("/dev/cu.")}
    filtered: list[str] = []
    for dev in devices:
        if dev.startswith("/dev/tty.") and dev[len("/dev/tty."):] in cu_ports:
            continue
        filtered.append(dev)
    return filtered


def list_serial_ports() -> list[str]:
    """Return available serial port device names (e.g. /dev/ttyACM0, /dev/cu.usbmodem*, COM3)."""
    return filter_serial_ports([p.device for p in list_ports.comports()])


def format_generator_amplitude(amplitude_dbm: float) -> int:
    """Format generator amplitude (-25..-15 dBm) per Arinst protocol section 2.4."""
    clamped = max(-25.0, min(-15.0, float(amplitude_dbm)))
    return int(round(((clamped + 15.0) * 100.0) + 10000.0))


def format_attenuation(attenuation_db: float) -> int:
    """Format input attenuation (-30..0 dB) per Arinst protocol section 2.5."""
    clamped = max(-30.0, min(0.0, float(attenuation_db)))
    return int(round((clamped * 100.0) + 10000.0))


def decode_scan_payload(
    payload: bytes,
    attenuation_db: float,
    expected_points: int | None = None,
) -> np.ndarray:
    """Decode big-endian 16-bit Arinst binary scan stream terminated by 0xFF 0xFF."""
    end_idx = payload.rfind(b"\xff\xff")
    if end_idx < 0:
        raise ProtocolError("Missing 0xFF 0xFF binary stream terminator")

    raw = payload[:end_idx]
    if len(raw) % 2 != 0:
        raise ProtocolError(f"Odd payload length before terminator: {len(raw)}")

    words = np.frombuffer(raw, dtype=">u2")
    if expected_points is not None and len(words) != expected_points:
        if len(words) < expected_points:
            raise ProtocolError(f"Expected {expected_points} points, got {len(words)}")
        words = words[:expected_points]

    # 11 LSB = encoded amplitude, 5 MSB = packet index
    data_11bit = words & 0x07FF
    # attenuation_db is in [-30.0, 0.0], so -attenuation_db adds +0..+30 dB compensation
    amplitudes = (800.0 - data_11bit.astype(np.float64)) / 10.0 - float(attenuation_db)
    return amplitudes


class ArinstSerialDevice(AnalyzerDevice):
    """Serial driver implementing Arinst SSA-TG LC R2 command set."""

    def __init__(self, baudrate: int = 115200, timeout_s: float = 3.0) -> None:
        self._baudrate = baudrate
        self._timeout_s = timeout_s
        self._ser: serial.Serial | None = None
        self._cmd_index = 0
        self._gen_enabled = False

    def connect(self, port: str) -> None:
        self.disconnect()
        self._ser = serial.Serial(
            port=port,
            baudrate=self._baudrate,
            timeout=self._timeout_s,
            write_timeout=self._timeout_s,
        )
        self._ser.reset_input_buffer()
        self._ser.reset_output_buffer()
        self._cmd_index = 0

    def disconnect(self) -> None:
        if self._ser is not None:
            try:
                if self._gen_enabled and self._ser.is_open:
                    self._send_simple(f"gof {self._next_idx()}\r\n")
            except Exception:
                pass
            try:
                self._ser.close()
            finally:
                self._ser = None
                self._gen_enabled = False

    def is_connected(self) -> bool:
        return self._ser is not None and self._ser.is_open

    def _next_idx(self) -> int:
        idx = self._cmd_index
        self._cmd_index += 1
        return idx

    def _require_serial(self) -> serial.Serial:
        if not self.is_connected() or self._ser is None:
            raise ProtocolError("Device is not connected")
        return self._ser

    def _send_simple(self, command: str) -> list[str]:
        ser = self._require_serial()
        ser.reset_input_buffer()
        ser.write(command.encode("ascii"))
        lines: list[str] = []
        deadline = time.monotonic() + self._timeout_s
        while time.monotonic() < deadline:
            raw = ser.readline()
            if not raw:
                continue
            text = raw.decode("ascii", errors="ignore").strip()
            if text:
                lines.append(text)
            if text == "complete":
                return lines
        raise ProtocolError(f"Timeout waiting for 'complete' after '{command.strip()}'")

    def set_generator(self, enabled: bool, freq_hz: int, amplitude_dbm: float) -> None:
        if not enabled:
            if self._gen_enabled:
                self._send_simple(f"gof {self._next_idx()}\r\n")
                self._gen_enabled = False
            return

        if not self._gen_enabled:
            self._send_simple(f"gon {self._next_idx()}\r\n")
            self._gen_enabled = True

        fmt_amp = format_generator_amplitude(amplitude_dbm)
        self._send_simple(f"sga {fmt_amp} {self._next_idx()}\r\n")
        self._send_simple(f"scf {int(freq_hz)} {self._next_idx()}\r\n")

    def scan(self, config: ScanConfig) -> ScanFrame:
        ser = self._require_serial()
        cmd_name = "scn22" if config.tracking else "scn20"
        fmt_atten = format_attenuation(config.attenuation_db)
        idx = self._next_idx()
        cmd = (
            f"{cmd_name} {config.start_hz} {config.stop_hz} {config.step_hz} "
            f"{config.timeout_ms} {config.adc_samples} {config.intermediate_freq_hz} "
            f"{fmt_atten} {idx}\r\n"
        )

        ser.reset_input_buffer()
        ser.write(cmd.encode("ascii"))

        # Read header lines until we see the echo of scn20/scn22
        deadline = time.monotonic() + max(self._timeout_s, 5.0)
        header_seen = False
        while time.monotonic() < deadline:
            line = ser.readline().decode("ascii", errors="ignore").strip()
            if line.startswith(cmd_name):
                header_seen = True
                break
        if not header_seen:
            raise ProtocolError("Did not receive scan header from Arinst")

        expected_bytes = config.point_count * 2 + 2
        buf = bytearray()
        while time.monotonic() < deadline:
            chunk = ser.read(max(1, expected_bytes - len(buf)))
            if not chunk:
                break
            buf.extend(chunk)
            if b"\xff\xff" in buf:
                break

        # Read remaining tail lines (<elapsed_time>\r\ncomplete\r\n)
        tail_buf = bytearray()
        while time.monotonic() < deadline:
            raw_line = ser.readline()
            if not raw_line:
                break
            tail_buf.extend(raw_line)
            if b"complete" in raw_line:
                break

        elapsed_ms = 0
        tail_text = tail_buf.decode("ascii", errors="ignore").strip().splitlines()
        if tail_text:
            digits = "".join(ch for ch in tail_text[0] if ch.isdigit())
            if digits:
                elapsed_ms = int(digits)

        amps = decode_scan_payload(bytes(buf), config.attenuation_db, expected_points=config.point_count)
        freqs = np.linspace(config.start_hz, config.stop_hz, len(amps), dtype=np.float64)
        return ScanFrame(freqs_hz=freqs, amplitudes_dbm=amps, elapsed_ms=elapsed_ms, timestamp=time.time())
