import time
import numpy as np

from arinst_studio.device.base import ScanFrame
from arinst_studio.dsp.measurements import (
    find_peaks,
    measure_filter_metrics,
    return_loss_to_swr,
)
from arinst_studio.dsp.traces import TraceProcessor


def test_trace_processor_hold_avg_and_calibration():
    proc = TraceProcessor(avg_window=2, waterfall_rows=10)
    freqs = np.array([100e6, 200e6, 300e6])

    f1 = ScanFrame(freqs, np.array([-50.0, -30.0, -60.0]), 10, time.time())
    t1 = proc.update(f1)
    assert np.allclose(t1.live, [-50.0, -30.0, -60.0])

    # Capture Thru calibration at frame 1
    proc.capture_thru_calibration()

    f2 = ScanFrame(freqs, np.array([-50.0, -33.0, -55.0]), 10, time.time())
    t2 = proc.update(f2)
    # With Thru calibration subtracted:
    assert np.allclose(t2.live, [0.0, -3.0, 5.0])
    assert t2.waterfall.shape == (10, 3)


def test_find_peaks_and_filter_metrics():
    freqs = np.linspace(2_400_000_000, 2_500_000_000, 201)
    # Gaussian bandpass centered at 2450 MHz with sigma = 10 MHz
    sigma = 10_000_000.0
    amps = -2.0 - 40.0 * (1.0 - np.exp(-0.5 * ((freqs - 2_450_000_000.0) / sigma) ** 2))

    peaks = find_peaks(freqs, amps, count=3)
    assert len(peaks) >= 1
    assert abs(peaks[0].freq_hz - 2_450_000_000.0) < 1_000_000.0

    metrics = measure_filter_metrics(freqs, amps)
    assert metrics.bw_3db_hz is not None
    assert metrics.q_factor is not None
    assert 7_500_000 < metrics.bw_3db_hz < 8_300_000


def test_flat_trace_returns_none_metrics_safely():
    freqs = np.linspace(100e6, 200e6, 51)
    flat = np.full(51, -80.0)
    metrics = measure_filter_metrics(freqs, flat)
    assert metrics.bw_3db_hz is None
    assert metrics.q_factor is None


def test_return_loss_to_swr():
    rl = np.array([-20.0, -10.0, 0.0])
    swr = return_loss_to_swr(rl)
    assert np.isclose(swr[0], 1.2222, atol=1e-3)
    assert np.isclose(swr[1], 1.9250, atol=1e-3)
    assert swr[2] >= 50.0
