import numpy as np
import pytest

from arinst_studio.device.arinst_serial import (
    ProtocolError,
    decode_scan_payload,
    filter_serial_ports,
    format_attenuation,
    format_generator_amplitude,
)
from arinst_studio.device.base import ScanConfig


def test_format_generator_amplitude():
    # PDF section 2.4.1: -17 dBm -> 9800
    assert format_generator_amplitude(-17.0) == 9800
    assert format_generator_amplitude(-15.0) == 10000
    assert format_generator_amplitude(-25.0) == 9000
    # Clamping out-of-range values
    assert format_generator_amplitude(-10.0) == 10000
    assert format_generator_amplitude(-40.0) == 9000


def test_format_attenuation():
    # PDF section 2.5.1: -15 dB -> 8500
    assert format_attenuation(-15.0) == 8500
    assert format_attenuation(0.0) == 10000
    assert format_attenuation(-30.0) == 7000
    # Clamping out-of-range values
    assert format_attenuation(5.0) == 10000
    assert format_attenuation(-50.0) == 7000


def test_decode_scan_payload_matches_pdf_example():
    # PDF section 2.5.1: first pair {31, 92} with -15 dB attenuation
    # val = (31 << 8) | 92 = 8028; data = 8028 & 0x07FF = 1884; index = 3
    # (800.0 - 1884) / 10.0 + 15.0 = -93.4 dBm
    payload = bytes([31, 92, 0xFF, 0xFF])
    amps = decode_scan_payload(payload, attenuation_db=-15.0, expected_points=1)
    assert len(amps) == 1
    assert np.isclose(amps[0], -93.4, atol=1e-4)


def test_decode_scan_payload_missing_terminator_raises():
    with pytest.raises(ProtocolError):
        decode_scan_payload(bytes([31, 92, 0, 1]), attenuation_db=0.0)


def test_scan_config_validation():
    with pytest.raises(ValueError):
        ScanConfig(start_hz=1_000_000_000, stop_hz=900_000_000, step_hz=1_000_000)
    with pytest.raises(ValueError):
        ScanConfig(start_hz=100_000_000, stop_hz=200_000_000, step_hz=0)


def test_filter_serial_ports_prefers_cu_on_macos():
    raw = ["/dev/tty.Bluetooth-Incoming-Port", "/dev/tty.usbmodem14101", "/dev/cu.usbmodem14101", "/dev/cu.Bluetooth-Incoming-Port"]
    mac_ports = filter_serial_ports(raw, system_name="Darwin")
    assert "/dev/cu.usbmodem14101" in mac_ports
    assert "/dev/tty.usbmodem14101" not in mac_ports
    assert filter_serial_ports(["COM3", "COM4"], system_name="Windows") == ["COM3", "COM4"]
