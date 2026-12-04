"""CSV trace exporter and Markdown lab report generator."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
import numpy as np


def export_csv(path: Path, freqs_hz: np.ndarray, traces: dict[str, np.ndarray | None]) -> Path:
    """Export frequency (Hz, MHz) and active trace arrays to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    active = {k: v for k, v in traces.items() if v is not None and len(v) == len(freqs_hz)}
    headers = ["freq_hz", "freq_mhz", *active.keys()]

    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        for i, f_hz in enumerate(freqs_hz):
            row = [f"{int(round(f_hz))}", f"{f_hz / 1e6:.6f}"]
            for arr in active.values():
                row.append(f"{float(arr[i]):.3f}")
            writer.writerow(row)
    return path


def export_markdown_report(
    path: Path,
    title: str,
    scan_summary: str,
    metrics: dict[str, str],
    ai_analysis: str,
    screenshot_path: Path | None = None,
) -> Path:
    """Generate a ready-to-submit Markdown lab report."""
    path.parent.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        f"# {title}",
        "",
        f"**Дата измерения:** {ts}  ",
        f"**Параметры сканирования:** {scan_summary}",
        "",
    ]

    if screenshot_path is not None:
        lines.extend([f"![График измерения]({screenshot_path.name})", ""])

    if metrics:
        lines.extend(["## Измеренные параметры", "", "| Параметр | Значение |", "|---|---|"])
        for k, v in metrics.items():
            lines.append(f"| {k} | {v} |")
        lines.append("")

    if ai_analysis.strip():
        lines.extend(["## Анализ (Gemini AI)", "", ai_analysis.strip(), ""])

    path.write_text("\n".join(lines), encoding="utf-8")
    return path
