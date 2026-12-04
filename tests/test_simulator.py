from arinst_studio.device.base import ScanConfig
from arinst_studio.device.simulator import SimulatorDevice


def test_simulator_scans_all_scenarios():
    sim = SimulatorDevice()
    sim.connect("SIMULATOR")
    assert sim.is_connected()

    cfg = ScanConfig(start_hz=2_400_000_000, stop_hz=2_500_000_000, step_hz=500_000)
    for scenario in ("spectrum", "bandpass_filter", "antenna_swr"):
        sim.set_scenario(scenario)
        frame = sim.scan(cfg)
        assert len(frame.freqs_hz) == 201
        assert len(frame.amplitudes_dbm) == 201
        assert frame.freqs_hz[0] == 2_400_000_000
        assert frame.freqs_hz[-1] == 2_500_000_000
        assert frame.elapsed_ms >= 1
