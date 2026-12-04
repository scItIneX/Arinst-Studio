from pathlib import Path
import numpy as np

from arinst_studio.dsp.measurements import PeakInfo
from arinst_studio.export.report import export_csv, export_markdown_report
from arinst_studio.export.screenshot import render_clean_plot_png


def test_render_clean_plot_png_creates_valid_png(tmp_path: Path):
    freqs = np.linspace(2_400_000_000, 2_500_000_000, 101)
    live = -60.0 + 30.0 * np.exp(-0.5 * ((freqs - 2_450_000_000) / 10_000_000) ** 2)
    out = tmp_path / "shot.png"

    png_bytes = render_clean_plot_png(
        freqs_hz=freqs,
        traces={"Live": live},
        markers=[PeakInfo(2_450_000_000.0, -30.0, 50)],
        title="Wi-Fi 2.4 GHz Test",
        y_label="Amplitude (dBm)",
        output_path=out,
    )
    assert png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert out.exists() and out.stat().st_size > 1000


def test_export_csv_and_markdown_report(tmp_path: Path):
    freqs = np.array([100e6, 200e6, 300e6])
    csv_path = export_csv(tmp_path / "trace.csv", freqs, {"Live": np.array([-50.0, -30.0, -60.0])})
    text = csv_path.read_text(encoding="utf-8")
    assert "freq_hz,freq_mhz,Live" in text
    assert "200.000000" in text

    md_path = export_markdown_report(
        tmp_path / "report.md",
        title="Lab 1",
        scan_summary="100-300 MHz, 3 pts",
        metrics={"BW -3 dB": "22.4 MHz", "Q": "108.8"},
        ai_analysis="Сигнал стабильный.",
        screenshot_path=None,
    )
    md = md_path.read_text(encoding="utf-8")
    assert "# Lab 1" in md
    assert "22.4 MHz" in md
    assert "Сигнал стабильный." in md
