"""Clean publication-grade plot PNG renderer and cross-platform clipboard helper."""

from __future__ import annotations

import io
from pathlib import Path
import platform
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from arinst_studio.dsp.measurements import PeakInfo
from arinst_studio.theme import find_cyrillic_font


_TRACE_COLORS: dict[str, tuple[int, int, int]] = {
    "Live": (255, 230, 0),        # #FFE600 RF Yellow
    "Max Hold": (0, 184, 255),    # #00B8FF Cyan
    "Min Hold": (59, 130, 246),   # #3B82F6 Royal Blue
    "Average": (34, 211, 102),    # #22D366 Green
    "Reference": (255, 152, 0),   # #FF9800 Amber
}


def _load_pil_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    font_path = find_cyrillic_font()
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def render_clean_plot_png(
    freqs_hz: np.ndarray,
    traces: dict[str, np.ndarray],
    markers: list[PeakInfo] | None = None,
    title: str = "Arinst SSA-TG LC R2",
    y_label: str = "Амплитуда (дБм)",
    y_min: float = -100.0,
    y_max: float = 0.0,
    width: int = 1200,
    height: int = 680,
    output_path: Path | None = None,
) -> bytes:
    """Render a crisp Arinst oscilloscope-style PNG of the spectrum/AFC plot."""
    img = Image.new("RGB", (width, height), (14, 16, 20))  # #0E1014 instrument bezel
    draw = ImageDraw.Draw(img)
    font = _load_pil_font(13)
    title_font = _load_pil_font(15)

    pad_l, pad_r, pad_t, pad_b = 80, 36, 54, 56
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    # Pure black oscilloscope interior with neutral graticule border
    draw.rectangle([pad_l, pad_t, pad_l + plot_w, pad_t + plot_h], fill=(0, 0, 0), outline=(92, 96, 102))

    # Grid lines (10x8)
    f_start_mhz = float(freqs_hz[0]) / 1e6 if len(freqs_hz) else 0.0
    f_stop_mhz = float(freqs_hz[-1]) / 1e6 if len(freqs_hz) else 1.0
    for i in range(11):
        x = pad_l + int(plot_w * i / 10)
        draw.line([(x, pad_t), (x, pad_t + plot_h)], fill=(74, 78, 84), width=1)
        f_val = f_start_mhz + (f_stop_mhz - f_start_mhz) * (i / 10.0)
        draw.text((x - 24, pad_t + plot_h + 8), f"{f_val:.1f}", fill=(41, 182, 246), font=font)

    for j in range(9):
        y = pad_t + int(plot_h * j / 8)
        draw.line([(pad_l, y), (pad_l + plot_w, y)], fill=(74, 78, 84), width=1)
        y_val = y_max - (y_max - y_min) * (j / 8.0)
        draw.text((14, y - 7), f"{y_val:6.1f}", fill=(230, 234, 240), font=font)

    # Title & axis labels (kept cleanly separated with zero overlap)
    draw.text((pad_l, 15), title, fill=(238, 242, 246), font=title_font)
    draw.text((width - pad_r - 130, 17), y_label, fill=(162, 171, 184), font=font)
    draw.text((pad_l + plot_w // 2 - 54, height - 24), "Частота (МГц)", fill=(162, 171, 184), font=font)

    def to_px(f_hz: float, amp: float) -> tuple[int, int]:
        f_span = max(1.0, float(freqs_hz[-1] - freqs_hz[0]))
        x_norm = (f_hz - float(freqs_hz[0])) / f_span
        y_norm = (y_max - amp) / max(1e-6, (y_max - y_min))
        px = pad_l + int(np.clip(x_norm, 0.0, 1.0) * plot_w)
        py = pad_t + int(np.clip(y_norm, 0.0, 1.0) * plot_h)
        return px, py

    # Draw traces
    legend_x = pad_l + 12
    for name, arr in traces.items():
        if arr is None or len(arr) != len(freqs_hz) or len(arr) < 2:
            continue
        color = _TRACE_COLORS.get(name, (238, 242, 246))
        pts = [to_px(float(f), float(a)) for f, a in zip(freqs_hz, arr)]
        draw.line(pts, fill=color, width=2)
        draw.rectangle([legend_x, pad_t + 10, legend_x + 12, pad_t + 18], fill=color)
        draw.text((legend_x + 16, pad_t + 7), name, fill=(238, 242, 246), font=font)
        legend_x += 100

    # Draw peak markers (diamond + label)
    if markers:
        for idx, m in enumerate(markers[:5], start=1):
            mx, my = to_px(m.freq_hz, m.amplitude_dbm)
            diamond = [(mx, my - 6), (mx + 6, my), (mx, my + 6), (mx - 6, my)]
            draw.polygon(diamond, fill=(255, 61, 0), outline=(255, 179, 0))
            draw.text(
                (mx + 8, my - 13),
                f"M{idx} {m.freq_hz / 1e6:.2f} МГц ({m.amplitude_dbm:.1f})",
                fill=(238, 242, 246),
                font=font,
            )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(png_bytes)

    return png_bytes


def copy_png_to_clipboard(png_bytes: bytes) -> bool:
    """Copy PNG bytes to system clipboard on Linux (Wayland/X11), macOS, or Windows."""
    sys_name = platform.system()
    if sys_name == "Linux":
        for cmd in (["wl-copy", "--type", "image/png"], ["xclip", "-selection", "clipboard", "-t", "image/png"]):
            try:
                proc = subprocess.run(cmd, input=png_bytes, check=True, timeout=3)
                if proc.returncode == 0:
                    return True
            except Exception:
                continue
        return False

    if sys_name == "Darwin":
        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(png_bytes)
                tmp_path = tmp.name
            script = f'set the clipboard to (read (POSIX file "{tmp_path}") as «class PNGf»)'
            subprocess.run(["osascript", "-e", script], check=True, timeout=5)
            return True
        except Exception:
            return False
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    if sys_name == "Windows":
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
                tmp.write(png_bytes)
                tmp_path = tmp.name
            ps_cmd = (
                "Add-Type -AssemblyName System.Windows.Forms; "
                f"[System.Windows.Forms.Clipboard]::SetImage([System.Drawing.Image]::FromFile('{tmp_path}'))"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], check=True, timeout=5)
            return True
        except Exception:
            return False
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    return False
