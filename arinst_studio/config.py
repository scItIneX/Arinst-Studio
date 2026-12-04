"""Configuration, band presets, and settings persistence."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path


DEFAULT_CONFIG_PATH = Path.home() / ".config" / "arinst_studio" / "config.json"

# Standard frequency presets in Hz: (start_hz, stop_hz, step_hz)
BAND_PRESETS: dict[str, tuple[int, int, int]] = {
    "FM 87.5-108 MHz": (87_500_000, 108_000_000, 100_000),
    "433 MHz ISM": (430_000_000, 440_000_000, 50_000),
    "GSM 900": (880_000_000, 960_000_000, 500_000),
    "1.5-1.7 GHz (Example)": (1_500_000_000, 1_700_000_000, 1_000_000),
    "Wi-Fi 2.4 GHz": (2_400_000_000, 2_500_000_000, 500_000),
    "Wi-Fi 5 GHz": (5_150_000_000, 5_850_000_000, 5_000_000),
    "Full 36-3000 MHz": (36_000_000, 3_000_000_000, 10_000_000),
}


@dataclass
class AppConfig:
    """User-configurable settings persisted across sessions."""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    last_port: str = ""
    use_simulator: bool = True
    avg_window: int = 4
    sidebar_theme: str = "light"
    show_waterfall: bool = False
    export_dir: str = str(Path.home() / "ArinstExports")
    custom_presets: dict[str, list[int]] = field(default_factory=dict)


def get_all_presets(cfg: AppConfig) -> dict[str, tuple[int, int, int]]:
    """Merge built-in band presets with user-saved custom presets."""
    merged = dict(BAND_PRESETS)
    for name, vals in cfg.custom_presets.items():
        if isinstance(vals, (list, tuple)) and len(vals) == 3:
            merged[name] = (int(vals[0]), int(vals[1]), int(vals[2]))
    return merged


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    """Load configuration from JSON, falling back to defaults if absent or invalid."""
    if not path.exists():
        return AppConfig()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return AppConfig()
    defaults = asdict(AppConfig())
    filtered = {k: data.get(k, v) for k, v in defaults.items()}
    return AppConfig(**filtered)


def save_config(cfg: AppConfig, path: Path = DEFAULT_CONFIG_PATH) -> None:
    """Persist configuration to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(cfg), indent=2, ensure_ascii=False), encoding="utf-8")
