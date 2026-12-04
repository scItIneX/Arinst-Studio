"""Trace processing: Live, Max Hold, Min Hold, Rolling Average, Reference, Thru Cal, Waterfall."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import numpy as np

from arinst_studio.device.base import ScanFrame


@dataclass
class ProcessedTraces:
    """Snapshot of all active trace arrays for plotting & analysis."""

    freqs_hz: np.ndarray
    live: np.ndarray
    max_hold: np.ndarray
    min_hold: np.ndarray
    averaged: np.ndarray
    reference: np.ndarray | None
    waterfall: np.ndarray
    is_calibrated: bool


class TraceProcessor:
    """Maintains multi-trace state and waterfall history across sweeps."""

    def __init__(self, avg_window: int = 4, waterfall_rows: int = 60) -> None:
        self._avg_window = max(1, min(16, int(avg_window)))
        self._waterfall_rows = max(10, int(waterfall_rows))
        self._history: deque[np.ndarray] = deque(maxlen=self._avg_window)
        self._freqs: np.ndarray | None = None
        self._last_raw: np.ndarray | None = None
        self._max_hold: np.ndarray | None = None
        self._min_hold: np.ndarray | None = None
        self._reference: np.ndarray | None = None
        self._cal_thru: np.ndarray | None = None
        self._waterfall: np.ndarray | None = None

    def set_avg_window(self, window: int) -> None:
        window = max(1, min(16, int(window)))
        if window != self._avg_window:
            self._avg_window = window
            self._history = deque(list(self._history)[-window:], maxlen=window)

    def reset_holds(self) -> None:
        self._history.clear()
        self._max_hold = None
        self._min_hold = None
        self._waterfall = None

    def capture_thru_calibration(self) -> bool:
        """Store current raw trace as 0 dB Thru baseline."""
        if self._last_raw is None:
            return False
        self._cal_thru = self._last_raw.copy()
        self.reset_holds()
        return True

    def clear_calibration(self) -> None:
        self._cal_thru = None
        self.reset_holds()

    def capture_reference(self) -> bool:
        """Freeze current processed trace as a comparison overlay."""
        if self._last_raw is None:
            return False
        if self._cal_thru is not None and len(self._cal_thru) == len(self._last_raw):
            self._reference = self._last_raw - self._cal_thru
        else:
            self._reference = self._last_raw.copy()
        return True

    def clear_reference(self) -> None:
        self._reference = None

    def update(self, frame: ScanFrame) -> ProcessedTraces:
        freqs = frame.freqs_hz
        raw = frame.amplitudes_dbm

        # Reset buffers if sweep length or frequency bounds changed
        if self._freqs is None or len(self._freqs) != len(freqs) or not np.allclose(self._freqs, freqs):
            self._freqs = freqs.copy()
            self._cal_thru = None
            self._reference = None
            self.reset_holds()

        self._last_raw = raw.copy()
        live = raw - self._cal_thru if self._cal_thru is not None else raw.copy()

        self._history.append(live)
        averaged = np.mean(np.stack(self._history, axis=0), axis=0)

        if self._max_hold is None:
            self._max_hold = live.copy()
            self._min_hold = live.copy()
        else:
            self._max_hold = np.maximum(self._max_hold, live)
            self._min_hold = np.minimum(self._min_hold, live)

        if self._waterfall is None:
            self._waterfall = np.tile(live, (self._waterfall_rows, 1))
        else:
            self._waterfall = np.roll(self._waterfall, shift=1, axis=0)
            self._waterfall[0, :] = live

        return ProcessedTraces(
            freqs_hz=freqs,
            live=live,
            max_hold=self._max_hold,
            min_hold=self._min_hold,
            averaged=averaged,
            reference=self._reference,
            waterfall=self._waterfall,
            is_calibrated=self._cal_thru is not None,
        )
