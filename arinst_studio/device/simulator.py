"""Built-in RF simulator for offline development, testing, and classroom demos."""

from __future__ import annotations

import time
import numpy as np

from arinst_studio.device.base import AnalyzerDevice, ScanConfig, ScanFrame


class SimulatorDevice(AnalyzerDevice):
    """Simulates realistic Arinst SSA-TG LC R2 sweeps without physical hardware."""

    SCENARIOS = ("spectrum", "bandpass_filter", "antenna_swr")

    def __init__(self) -> None:
        self._connected = False
        self._scenario = "spectrum"
        self._gen_enabled = False
        self._gen_freq_hz = 1_000_000_000
        self._gen_amp_dbm = -20.0
        self._rng = np.random.default_rng(42)
        self._phase = 0.0

    def set_scenario(self, scenario: str) -> None:
        if scenario in self.SCENARIOS:
            self._scenario = scenario

    def get_scenario(self) -> str:
        return self._scenario

    def connect(self, port: str = "SIMULATOR") -> None:
        self._connected = True

    def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def set_generator(self, enabled: bool, freq_hz: int, amplitude_dbm: float) -> None:
        self._gen_enabled = enabled
        self._gen_freq_hz = freq_hz
        self._gen_amp_dbm = max(-25.0, min(-15.0, amplitude_dbm))

    def scan(self, config: ScanConfig) -> ScanFrame:
        t0 = time.perf_counter()
        n = config.point_count
        freqs = np.linspace(config.start_hz, config.stop_hz, n, dtype=np.float64)
        span = max(1.0, float(config.stop_hz - config.start_hz))
        center = 0.5 * (config.start_hz + config.stop_hz)
        self._phase += 0.25

        noise = self._rng.normal(-86.0, 1.4, size=n)

        if self._scenario == "bandpass_filter" or config.tracking:
            # Simulate a 4th-order bandpass filter centered at mid-span (or 2.44 GHz if in band)
            f0 = 2_440_000_000.0 if config.start_hz <= 2_440_000_000 <= config.stop_hz else center
            bw = span * 0.18
            norm_offset = (freqs - f0) / (bw * 0.5)
            insertion_loss = -1.8 - 10.0 * np.log10(1.0 + (norm_offset ** 6))
            ripple = 0.35 * np.sin(norm_offset * 5.0) * np.exp(-0.3 * norm_offset ** 2)
            amps = np.maximum(-95.0, self._gen_amp_dbm + insertion_loss + ripple + self._rng.normal(0.0, 0.4, n))
        elif self._scenario == "antenna_swr":
            # Simulate a resonant antenna return loss dip around center
            f0 = center + 0.04 * span * np.sin(self._phase * 0.1)
            bw = span * 0.12
            dip = -22.0 * np.exp(-0.5 * ((freqs - f0) / (bw * 0.4)) ** 2)
            amps = -2.0 + dip + self._rng.normal(0.0, 0.35, n)
        else:
            # Realistic RF spectrum with main carrier, sidebands, harmonics, and drifting signal
            amps = noise.copy()
            f_main = center - 0.18 * span
            f_sec = center + 0.22 * span
            f_drift = center + 0.08 * span * np.sin(self._phase * 0.5)
            w = span * 0.012
            amps += 48.0 * np.exp(-0.5 * ((freqs - f_main) / w) ** 2)
            amps += 34.0 * np.exp(-0.5 * ((freqs - f_sec) / (w * 1.4)) ** 2)
            amps += (26.0 + 4.0 * np.sin(self._phase)) * np.exp(-0.5 * ((freqs - f_drift) / (w * 0.9)) ** 2)
            if self._gen_enabled and config.start_hz <= self._gen_freq_hz <= config.stop_hz:
                amps += 52.0 * np.exp(-0.5 * ((freqs - self._gen_freq_hz) / (w * 0.8)) ** 2)

        time.sleep(0.03)
        elapsed_ms = max(12, int((time.perf_counter() - t0) * 1000))
        return ScanFrame(freqs_hz=freqs, amplitudes_dbm=amps, elapsed_ms=elapsed_ms, timestamp=time.time())
