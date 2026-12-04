import time
import dearpygui.dearpygui as dpg

from arinst_studio.main import ArinstStudioApp


def test_app_smoke_builds_and_processes_simulated_frame(tmp_path, monkeypatch):
    monkeypatch.setattr("arinst_studio.main.save_config", lambda cfg: None)
    monkeypatch.setattr("arinst_studio.main.load_config", lambda: __import__("arinst_studio.config", fromlist=["AppConfig"]).AppConfig())

    app = ArinstStudioApp()
    app.build_ui()
    app.start_worker()
    app._on_toggle_run(1, None, None)

    deadline = time.monotonic() + 3.0
    frames_seen = 0
    while time.monotonic() < deadline and frames_seen < 3:
        before = app.last_traces
        app._process_queues()
        if app.last_traces is not None and app.last_traces is not before:
            frames_seen += 1
        time.sleep(0.02)

    assert app.last_traces is not None
    assert frames_seen >= 1
    assert len(app.last_traces.live) > 10

    # Verify live theme toggle between light (original Arinst) and dark (graphite)
    assert app.cfg.sidebar_theme == "light"
    app._on_toggle_theme()
    assert app.cfg.sidebar_theme == "dark"
    app._on_toggle_theme()
    assert app.cfg.sidebar_theme == "light"

    # Verify PNG rendering works from live traces
    png_out = tmp_path / "smoke_plot.png"
    png_bytes = app._build_current_png(output_path=png_out)
    assert png_bytes is not None and png_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    assert png_out.exists()

    app._on_toggle_run(1, None, None)
    app.shutdown()
