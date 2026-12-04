"""Abstract analyzer interface and scan data models."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import numpy as np


MIN_FREQ_HZ = 36_000_000
MAX_FREQ_HZ = 5_990_000_000


@dataclass
class ScanConfig:
    """Configuration for a single frequency sweep."""

    start_hz: int
    stop_hz: int
    step_hz: int
    attenuation_db: float = 0.0
    tracking: bool = False
    timeout_ms: int = 200
    adc_samples: int = 20
    intermediate_freq_hz: int = 10_700_000

    def __post_init__(self) -> None:
        if self.start_hz >= self.stop_hz:
            raise ValueError("start_hz must be strictly less than stop_hz")
        if self.step_hz <= 0:
            raise ValueError("step_hz must be positive")
        self.attenuation_db = max(-30.0, min(0.0, float(self.attenuation_db)))

    @property
    def point_count(self) -> int:
        return int((self.stop_hz - self.start_hz) // self.step_hz) + 1


@dataclass
class ScanFrame:
    """Single completed sweep frame."""

    freqs_hz: np.ndarray
    amplitudes_dbm: np.ndarray
    elapsed_ms: int
    timestamp: float


class AnalyzerDevice(ABC):
    """Unified interface for both real Arinst hardware and the built-in simulator."""

    @abstractmethod
    def connect(self, port: str) -> None:
        """Open connection to the device."""

    @abstractmethod
    def disconnect(self) -> None:
        """Close connection to the device."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Return True when the device is ready for commands."""

    @abstractmethod
    def set_generator(self, enabled: bool, freq_hz: int, amplitude_dbm: float) -> None:
        """Configure the built-in tracking/CW generator."""

    @abstractmethod
    def scan(self, config: ScanConfig) -> ScanFrame:
        """Perform a single sweep and return decoded amplitudes."""
