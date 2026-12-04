from pathlib import Path
from arinst_studio.config import AppConfig, BAND_PRESETS, get_all_presets, load_config, save_config


def test_config_roundtrip(tmp_path: Path):
    cfg_file = tmp_path / "config.json"
    cfg = AppConfig(
        gemini_api_key="test-key",
        last_port="/dev/ttyACM0",
        avg_window=8,
        sidebar_theme="dark",
        show_waterfall=True,
        custom_presets={"My Lab Band": [144_000_000, 146_000_000, 25_000]},
    )
    save_config(cfg, path=cfg_file)
    loaded = load_config(path=cfg_file)
    assert loaded.gemini_api_key == "test-key"
    assert loaded.last_port == "/dev/ttyACM0"
    assert loaded.avg_window == 8
    assert loaded.sidebar_theme == "dark"
    assert loaded.show_waterfall is True
    assert AppConfig().sidebar_theme == "light"
    assert AppConfig().show_waterfall is False
    assert "Wi-Fi 2.4 GHz" in BAND_PRESETS
    all_presets = get_all_presets(loaded)
    assert all_presets["My Lab Band"] == (144_000_000, 146_000_000, 25_000)
