"""Right-side Arinst oscilloscope viewport: pure black plot, surrounding telemetry & optional waterfall."""

from __future__ import annotations

import numpy as np
import dearpygui.dearpygui as dpg

from arinst_studio.dsp.measurements import PeakInfo
from arinst_studio.dsp.traces import ProcessedTraces
from arinst_studio.theme import COLORS


def _build_arinst_lut() -> np.ndarray:
    """Create a 256x4 RGBA lookup table starting from pure black #000000 for the waterfall."""
    stops = np.array([
        [0, 0, 0],         # noise floor / pure black
        [0, 64, 148],      # deep RF blue
        [0, 184, 255],     # cyan
        [255, 230, 0],     # RF yellow
        [239, 68, 68],     # peak red
    ], dtype=np.float32) / 255.0
    x = np.linspace(0, len(stops) - 1, 256)
    lut = np.zeros((256, 4), dtype=np.float32)
    for c in range(3):
        lut[:, c] = np.interp(x, np.arange(len(stops)), stops[:, c])
    lut[:, 3] = 1.0
    return lut


def _fmt_freq_ru(mhz: float) -> str:
    if mhz >= 1000.0:
        return f"{mhz / 1000.0:.3f} ГГц"
    return f"{mhz:.2f} МГц"


class PlotView:
    """Renders the pitch-black Arinst spectrum/AFC screen with top/left/bottom telemetry strips."""

    WF_WIDTH = 256
    WF_HEIGHT = 60

    def __init__(self, themes: dict) -> None:
        self.themes = themes
        self._lut = _build_arinst_lut()
        self.plot_id: int | str = 0
        self.x_axis: int | str = 0
        self.y_axis: int | str = 0
        self.series_live: int | str = 0
        self.series_max: int | str = 0
        self.series_min: int | str = 0
        self.series_avg: int | str = 0
        self.series_ref: int | str = 0
        self.series_peaks: int | str = 0
        self.marker_m1: int | str = 0
        self.marker_m2: int | str = 0
        self.wf_container: int | str = 0
        self.wf_texture: int | str = 0
        self._wf_buf = np.zeros((self.WF_HEIGHT, self.WF_WIDTH, 4), dtype=np.float32)

        # Surrounding oscilloscope telemetry text widgets
        self.mode_title_text: int | str = 0
        self.gen_badge_text: int | str = 0
        self.mkr1_text: int | str = 0
        self.mkr2_text: int | str = 0
        self.ref_val_text: int | str = 0
        self.atten_val_text: int | str = 0
        self.step_y_val_text: int | str = 0
        self.bw3_val_text: int | str = 0
        self.q_val_text: int | str = 0
        self.start_val_text: int | str = 0
        self.span_val_text: int | str = 0
        self.center_val_text: int | str = 0
        self.step_x_val_text: int | str = 0
        self.stop_val_text: int | str = 0
        self.sweep_val_text: int | str = 0

    def build(self, show_waterfall: bool = False) -> None:
        with dpg.texture_registry():
            self.wf_texture = dpg.add_raw_texture(
                width=self.WF_WIDTH,
                height=self.WF_HEIGHT,
                default_value=self._wf_buf.ravel(),
                format=dpg.mvFormat_Float_rgba,
            )

        with dpg.child_window(border=True, no_scrollbar=True) as canvas:
            dpg.bind_item_theme(canvas, self.themes["canvas_black"])
            # 1. Top Overlay Strip (mode title + generator status on left, Mkr 1 / Mkr 2 on right)
            with dpg.child_window(height=50, border=False, no_scrollbar=True) as top_strip:
                dpg.bind_item_theme(top_strip, self.themes["canvas_black"])
                with dpg.table(header_row=False, borders_innerH=False, borders_outerH=False, borders_innerV=False, borders_outerV=False):
                    dpg.add_table_column(init_width_or_weight=1.0)
                    dpg.add_table_column(width_fixed=True, init_width_or_weight=410)
                    with dpg.table_row():
                        with dpg.group():
                            self.mode_title_text = dpg.add_text("Спектр (scn20)", color=COLORS["fg_light"])
                            self.gen_badge_text = dpg.add_text("Генератор: выкл", color=COLORS["fg_dim"])
                        with dpg.group():
                            self.mkr1_text = dpg.add_text("Mkr 1:  2440.00 МГц;   — дБм", color=COLORS["fg_light"])
                            self.mkr2_text = dpg.add_text("Mkr 2:  2460.00 МГц;   — дБм", color=COLORS["fg_light"])

            # 2. Middle Row: Left Y-Axis Telemetry Column + Pure Black Plot + Optional Waterfall
            with dpg.child_window(height=-56, border=False, no_scrollbar=True) as mid_area:
                dpg.bind_item_theme(mid_area, self.themes["canvas_black"])
                with dpg.group(horizontal=True):
                    with dpg.child_window(width=90, height=-1, border=False, no_scrollbar=True) as y_strip:
                        dpg.bind_item_theme(y_strip, self.themes["canvas_black"])
                        dpg.add_spacer(height=4)
                        dpg.add_text("Опорный", color=COLORS["fg_dim"])
                        dpg.add_text("уровень", color=COLORS["fg_dim"])
                        self.ref_val_text = dpg.add_text("0 дБм", color=COLORS["fg_light"])
                        dpg.add_spacer(height=8)
                        dpg.add_text("Аттен", color=COLORS["fg_dim"])
                        self.atten_val_text = dpg.add_text("0 дБ", color=COLORS["fg_light"])
                        dpg.add_spacer(height=8)
                        dpg.add_text("Шаг", color=COLORS["fg_dim"])
                        self.step_y_val_text = dpg.add_text("10 дБ", color=COLORS["fg_light"])
                        dpg.add_spacer(height=14)
                        dpg.add_text("BW -3дБ", color=COLORS["fg_dim"])
                        self.bw3_val_text = dpg.add_text("—", color=COLORS["cyan_readout"])
                        dpg.add_spacer(height=6)
                        dpg.add_text("Q-фактор", color=COLORS["fg_dim"])
                        self.q_val_text = dpg.add_text("—", color=COLORS["cyan_readout"])

                    with dpg.child_window(width=-1, height=-1, border=False, no_scrollbar=True) as plot_col:
                        dpg.bind_item_theme(plot_col, self.themes["canvas_black"])
                        plot_h = -165 if show_waterfall else -1
                        self.plot_id = dpg.add_plot(label="", height=plot_h, width=-1, crosshairs=True)
                        dpg.bind_item_theme(self.plot_id, self.themes["plot_oscilloscope"])
                        dpg.add_plot_legend(parent=self.plot_id)
                        self.x_axis = dpg.add_plot_axis(dpg.mvXAxis, label="", parent=self.plot_id)
                        self.y_axis = dpg.add_plot_axis(dpg.mvYAxis, label="", parent=self.plot_id)
                        dpg.set_axis_limits(self.y_axis, -105.0, 0.0)

                        self.series_ref = dpg.add_line_series([], [], label="Reference", parent=self.y_axis)
                        self.series_min = dpg.add_line_series([], [], label="Min Hold", parent=self.y_axis)
                        self.series_max = dpg.add_line_series([], [], label="Max Hold", parent=self.y_axis)
                        self.series_avg = dpg.add_line_series([], [], label="Average", parent=self.y_axis)
                        self.series_live = dpg.add_line_series([], [], label="Live", parent=self.y_axis)
                        self.series_peaks = dpg.add_scatter_series([], [], label="Peaks", parent=self.y_axis)

                        dpg.bind_item_theme(self.series_live, self.themes["live"])
                        dpg.bind_item_theme(self.series_max, self.themes["max_hold"])
                        dpg.bind_item_theme(self.series_min, self.themes["min_hold"])
                        dpg.bind_item_theme(self.series_avg, self.themes["avg"])
                        dpg.bind_item_theme(self.series_ref, self.themes["ref"])
                        dpg.bind_item_theme(self.series_peaks, self.themes["peaks"])

                        self.marker_m1 = dpg.add_drag_line(
                            label="Mkr1", color=[255, 230, 0, 220], vertical=True, default_value=2440.0, parent=self.plot_id,
                        )
                        self.marker_m2 = dpg.add_drag_line(
                            label="Mkr2", color=[0, 184, 255, 220], vertical=True, default_value=2460.0, parent=self.plot_id,
                        )

                        with dpg.child_window(height=-1, border=False, show=show_waterfall) as self.wf_container:
                            dpg.bind_item_theme(self.wf_container, self.themes["canvas_black"])
                            dpg.add_text("Водопад (спектрограмма)", color=COLORS["fg_dim"])
                            dpg.add_image(self.wf_texture, width=-1, height=-1)

            # 3. Bottom 3-Column X-Axis Telemetry Footer (Start/Center/Stop + Span/Step/Sweep)
            with dpg.child_window(height=-1, border=False, no_scrollbar=True) as footer:
                dpg.bind_item_theme(footer, self.themes["canvas_black"])
                with dpg.table(header_row=False, borders_innerH=False, borders_outerH=False, borders_innerV=False, borders_outerV=False):
                    dpg.add_table_column(init_width_or_weight=1.0)
                    dpg.add_table_column(init_width_or_weight=1.0)
                    dpg.add_table_column(init_width_or_weight=1.0)
                    with dpg.table_row():
                        with dpg.group():
                            with dpg.group(horizontal=True):
                                dpg.add_text("Старт ", color=COLORS["fg_dim"])
                                self.start_val_text = dpg.add_text("2400.00 МГц", color=COLORS["cyan_readout"])
                            with dpg.group(horizontal=True):
                                dpg.add_text("Полоса", color=COLORS["fg_dim"])
                                self.span_val_text = dpg.add_text("100.00 МГц", color=COLORS["cyan_readout"])
                        with dpg.group():
                            with dpg.group(horizontal=True):
                                dpg.add_text("Центр", color=COLORS["fg_dim"])
                                self.center_val_text = dpg.add_text("2450.00 МГц", color=COLORS["cyan_readout"])
                            with dpg.group(horizontal=True):
                                dpg.add_text("Шаг  ", color=COLORS["fg_dim"])
                                self.step_x_val_text = dpg.add_text("500.0 кГц", color=COLORS["cyan_readout"])
                        with dpg.group():
                            with dpg.group(horizontal=True):
                                dpg.add_text("Стоп     ", color=COLORS["fg_dim"])
                                self.stop_val_text = dpg.add_text("2500.00 МГц", color=COLORS["cyan_readout"])
                            with dpg.group(horizontal=True):
                                dpg.add_text("Развёртка", color=COLORS["fg_dim"])
                                self.sweep_val_text = dpg.add_text("— мс (— тчк)", color=COLORS["cyan_readout"])

    def set_waterfall_visible(self, show: bool) -> None:
        dpg.configure_item(self.wf_container, show=show)
        dpg.configure_item(self.plot_id, height=-165 if show else -1)

    def update_telemetry(
        self,
        mode_title: str,
        gen_active: bool,
        gen_amp_dbm: float,
        is_calibrated: bool,
        start_mhz: float,
        stop_mhz: float,
        step_khz: float,
        atten_db: float,
        y_min: float,
        y_max: float,
        elapsed_ms: int,
        point_count: int,
        m1_mhz: float,
        m1_val: float | None,
        m2_mhz: float,
        m2_val: float | None,
        unit: str,
        bw3_str: str,
        q_str: str,
    ) -> None:
        norm_suffix = " (нормализовано)" if is_calibrated else ""
        dpg.set_value(self.mode_title_text, f"{mode_title}{norm_suffix}")

        if gen_active:
            dpg.set_value(self.gen_badge_text, f"Генератор: {gen_amp_dbm:.1f} дБм{norm_suffix}")
            dpg.configure_item(self.gen_badge_text, color=COLORS["status_red"])
        else:
            dpg.set_value(self.gen_badge_text, f"Генератор: выкл{norm_suffix}")
            dpg.configure_item(self.gen_badge_text, color=COLORS["fg_dim"])

        if m1_val is not None and m2_val is not None:
            dpg.set_value(self.mkr1_text, f"Mkr 1:  {m1_mhz:8.2f} МГц;  {m1_val:6.1f} {unit}")
            dpg.set_value(
                self.mkr2_text,
                f"Mkr 2:  {m2_mhz:8.2f} МГц;  {m2_val:6.1f} {unit}   (Δ {m2_mhz - m1_mhz:+.2f} МГц)",
            )
        else:
            dpg.set_value(self.mkr1_text, f"Mkr 1:  {m1_mhz:8.2f} МГц;   — {unit}")
            dpg.set_value(self.mkr2_text, f"Mkr 2:  {m2_mhz:8.2f} МГц;   — {unit}")

        dpg.set_value(self.ref_val_text, f"{y_max:.0f} дБм")
        dpg.set_value(self.atten_val_text, f"{abs(atten_db):.0f} дБ")
        dpg.set_value(self.step_y_val_text, f"{max(1.0, (y_max - y_min) / 10.0):.0f} дБ")
        dpg.set_value(self.bw3_val_text, bw3_str)
        dpg.set_value(self.q_val_text, q_str)

        center_mhz = 0.5 * (start_mhz + stop_mhz)
        span_mhz = max(0.0, stop_mhz - start_mhz)
        dpg.set_value(self.start_val_text, _fmt_freq_ru(start_mhz))
        dpg.set_value(self.span_val_text, _fmt_freq_ru(span_mhz))
        dpg.set_value(self.center_val_text, _fmt_freq_ru(center_mhz))
        dpg.set_value(self.step_x_val_text, f"{step_khz:.1f} кГц")
        dpg.set_value(self.stop_val_text, _fmt_freq_ru(stop_mhz))
        pts_text = f"{point_count} тчк" if point_count > 0 else "—"
        ms_text = f"{elapsed_ms} мс" if elapsed_ms > 0 else "—"
        dpg.set_value(self.sweep_val_text, f"{ms_text} ({pts_text})")

    def update(
        self,
        traces: ProcessedTraces,
        peaks: list[PeakInfo],
        show_live: bool,
        show_max: bool,
        show_min: bool,
        show_avg: bool,
        y_min: float,
        y_max: float,
        y_values_override: np.ndarray | None = None,
    ) -> None:
        freqs_mhz = (traces.freqs_hz / 1e6).tolist()
        live_vals = y_values_override if y_values_override is not None else traces.live

        dpg.set_value(self.series_live, [freqs_mhz, live_vals.tolist()] if show_live else [[], []])
        dpg.set_value(self.series_max, [freqs_mhz, traces.max_hold.tolist()] if show_max and y_values_override is None else [[], []])
        dpg.set_value(self.series_min, [freqs_mhz, traces.min_hold.tolist()] if show_min and y_values_override is None else [[], []])
        dpg.set_value(self.series_avg, [freqs_mhz, traces.averaged.tolist()] if show_avg and y_values_override is None else [[], []])

        if traces.reference is not None and y_values_override is None:
            dpg.set_value(self.series_ref, [freqs_mhz, traces.reference.tolist()])
        else:
            dpg.set_value(self.series_ref, [[], []])

        if peaks and y_values_override is None:
            dpg.set_value(self.series_peaks, [[p.freq_hz / 1e6 for p in peaks], [p.amplitude_dbm for p in peaks]])
        else:
            dpg.set_value(self.series_peaks, [[], []])

        wf = traces.waterfall
        if wf.shape[1] >= 2:
            x_src = np.linspace(0, 1, wf.shape[1])
            x_dst = np.linspace(0, 1, self.WF_WIDTH)
            rows = min(self.WF_HEIGHT, wf.shape[0])
            norm_span = max(1.0, y_max - y_min)
            for r in range(rows):
                interp_row = np.interp(x_dst, x_src, wf[r])
                idx = np.clip(((interp_row - y_min) / norm_span) * 255.0, 0, 255).astype(np.int32)
                self._wf_buf[r] = self._lut[idx]
            dpg.set_value(self.wf_texture, self._wf_buf.ravel())
