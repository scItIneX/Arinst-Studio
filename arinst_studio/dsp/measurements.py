"""RF peak detection, filter bandwidth / Q-factor metrics, and SWR conversion."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class PeakInfo:
    """Detected spectral peak."""

    freq_hz: float
    amplitude_dbm: float
    index: int


@dataclass
class FilterMetrics:
    """Automatic bandpass / resonance characteristics."""

    center_freq_hz: float
    peak_db: float
    bw_3db_hz: float | None
    bw_6db_hz: float | None
    q_factor: float | None
    ripple_db: float | None


def find_peaks(
    freqs_hz: np.ndarray,
    amps_dbm: np.ndarray,
    count: int = 5,
    min_prominence_db: float = 3.0,
) -> list[PeakInfo]:
    """Find top local maxima above the median noise floor."""
    n = len(amps_dbm)
    if n < 3:
        if n == 0:
            return []
        idx = int(np.argmax(amps_dbm))
        return [PeakInfo(float(freqs_hz[idx]), float(amps_dbm[idx]), idx)]

    noise_floor = float(np.median(amps_dbm))
    candidates: list[PeakInfo] = []
    for i in range(1, n - 1):
        if amps_dbm[i] >= amps_dbm[i - 1] and amps_dbm[i] > amps_dbm[i + 1]:
            if amps_dbm[i] - noise_floor >= min_prominence_db:
                candidates.append(PeakInfo(float(freqs_hz[i]), float(amps_dbm[i]), i))

    if not candidates:
        idx = int(np.argmax(amps_dbm))
        if float(amps_dbm[idx]) - noise_floor >= min_prominence_db:
            return [PeakInfo(float(freqs_hz[idx]), float(amps_dbm[idx]), idx)]
        return []

    candidates.sort(key=lambda p: p.amplitude_dbm, reverse=True)
    return candidates[:count]


def _crossing_bandwidth(freqs_hz: np.ndarray, amps_db: np.ndarray, peak_idx: int, drop_db: float) -> tuple[float | None, float | None, float | None]:
    """Find interpolated left/right -drop_db crossings around peak_idx."""
    threshold = float(amps_db[peak_idx]) - drop_db
    left_freq: float | None = None
    right_freq: float | None = None

    for i in range(peak_idx, 0, -1):
        if amps_db[i] >= threshold > amps_db[i - 1]:
            denom = amps_db[i] - amps_db[i - 1]
            t = (threshold - amps_db[i - 1]) / denom if denom != 0 else 0.5
            left_freq = float(freqs_hz[i - 1] + t * (freqs_hz[i] - freqs_hz[i - 1]))
            break

    for i in range(peak_idx, len(amps_db) - 1):
        if amps_db[i] >= threshold > amps_db[i + 1]:
            denom = amps_db[i] - amps_db[i + 1]
            t = (amps_db[i] - threshold) / denom if denom != 0 else 0.5
            right_freq = float(freqs_hz[i] + t * (freqs_hz[i + 1] - freqs_hz[i]))
            break

    if left_freq is None or right_freq is None or right_freq <= left_freq:
        return None, left_freq, right_freq
    return right_freq - left_freq, left_freq, right_freq


def measure_filter_metrics(freqs_hz: np.ndarray, amps_db: np.ndarray) -> FilterMetrics:
    """Compute -3 dB / -6 dB bandwidth, Q-factor, and passband ripple."""
    if len(freqs_hz) < 3 or len(amps_db) < 3:
        return FilterMetrics(0.0, 0.0, None, None, None, None)

    peak_idx = int(np.argmax(amps_db))
    peak_db = float(amps_db[peak_idx])
    center_freq = float(freqs_hz[peak_idx])

    bw_3db, left_3, right_3 = _crossing_bandwidth(freqs_hz, amps_db, peak_idx, 3.0)
    bw_6db, _, _ = _crossing_bandwidth(freqs_hz, amps_db, peak_idx, 6.0)

    q_factor: float | None = None
    ripple_db: float | None = None
    if bw_3db is not None and bw_3db > 0.0:
        f_mid = 0.5 * (left_3 + right_3) if (left_3 is not None and right_3 is not None) else center_freq
        center_freq = f_mid
        q_factor = f_mid / bw_3db
        mask = (freqs_hz >= left_3) & (freqs_hz <= right_3)
        if np.any(mask):
            passband = amps_db[mask]
            ripple_db = float(np.max(passband) - np.min(passband))

    return FilterMetrics(
        center_freq_hz=center_freq,
        peak_db=peak_db,
        bw_3db_hz=bw_3db,
        bw_6db_hz=bw_6db,
        q_factor=q_factor,
        ripple_db=ripple_db,
    )


def return_loss_to_swr(return_loss_db: np.ndarray) -> np.ndarray:
    """Convert scalar return loss (dB, negative values like -20 dB) to VSWR (>= 1.0)."""
    rl_mag = np.maximum(0.15, -np.asarray(return_loss_db, dtype=np.float64))
    gamma = np.power(10.0, -rl_mag / 20.0)
    gamma = np.clip(gamma, 0.0, 0.98)
    return (1.0 + gamma) / (1.0 - gamma)
