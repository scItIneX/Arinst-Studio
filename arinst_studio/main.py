"""Main application entry point for Arinst Spectrum Studio."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import queue
import threading
import time
import numpy as np
import dearpygui.dearpygui as dpg

from arinst_studio.ai.gemini_client import PRESET_PROMPTS, analyze_spectrum_with_gemini, list_gemini_models
from arinst_studio.config import AppConfig, get_all_presets, load_config, save_config
from arinst_studio.device.arinst_serial import ArinstSerialDevice, list_serial_ports
from arinst_studio.device.base import AnalyzerDevice, ScanConfig, ScanFrame
from arinst_studio.device.simulator import SimulatorDevice
from arinst_studio.dsp.measurements import find_peaks, measure_filter_metrics, return_loss_to_swr
from arinst_studio.dsp.traces import ProcessedTraces, TraceProcessor
from arinst_studio.export.report import export_csv, export_markdown_report
from arinst_studio.export.screenshot import copy_png_to_clipboard, render_clean_plot_png
from arinst_studio.theme import COLORS, apply_arinst_theme
from arinst_studio.ui.analysis_dock import AnalysisDock
from arinst_studio.ui.control_panel import ControlPanel
from arinst_studio.ui.plot_view import PlotView
from arinst_studio.ui.top_bar import TopBar


class ArinstStudioApp:
    """Coordinates Dear PyGui UI, background sweep worker, DSP, Gemini AI, and export."""

    def __init__(self) -> None:
        self.cfg: AppConfig = load_config()
        if self.cfg.sidebar_theme not in ("light", "dark"):
            self.cfg.sidebar_theme = "light"

        self.sim_device = SimulatorDevice()
        self.serial_device = ArinstSerialDevice()
        self.device: AnalyzerDevice = self.sim_device if self.cfg.use_simulator else self.serial_device
        if self.cfg.use_simulator:
            self.sim_device.connect("SIMULATOR")

        self.processor = TraceProcessor(avg_window=self.cfg.avg_window)
        self.last_traces: ProcessedTraces | None = None
        self.last_ai_text: str = ""
        self.last_screenshot_path: Path | None = None
        self._pending_screenshot_png: bytes | None = None
        self.last_elapsed_ms: int = 0

        self._running = False
        self._single_requested = False
        self._stop_event = threading.Event()
        self._config_lock = threading.Lock()
        self._cached_scan_config = ScanConfig(start_hz=2_400_000_000, stop_hz=2_500_000_000, step_hz=500_000)
        self._frame_queue: queue.Queue[ScanFrame] = queue.Queue(maxsize=4)
        self._ai_queue: queue.Queue[str] = queue.Queue(maxsize=4)
        self._models_queue: queue.Queue[tuple[bool, list[str], str]] = queue.Queue(maxsize=4)
        self._status_queue: queue.Queue[str] = queue.Queue(maxsize=16)

        self.themes: dict = {}
        self.top_bar: TopBar | None = None
        self.controls: ControlPanel | None = None
        self.plot_view: PlotView | None = None
        self.dock: AnalysisDock | None = None
        self.sidebar_container: int | str = 0
        self.status_text: int | str = 0
        self._worker_thread: threading.Thread | None = None

    def build_ui(self) -> None:
        dpg.create_context()
        self.themes = apply_arinst_theme()

        callbacks = {
            "toggle_theme": self._on_toggle_theme,
            "refresh_ports": self._on_refresh_ports,
            "connect": self._on_connect,
            "toggle_simulator": self._on_toggle_simulator,
            "change_scenario": self._on_change_scenario,
            "toggle_run": self._on_toggle_run,
            "single_scan": self._on_single_scan,
            "screenshot": self._on_screenshot,
            "export_csv": self._on_export_csv,
            "export_report": self._on_export_report,
            "apply_preset": self._on_apply_preset,
            "save_custom_preset": self._on_save_custom_preset,
            "delete_custom_preset": self._on_delete_custom_preset,
            "sync_from_start_stop": self._on_sync_start_stop,
            "sync_from_center_span": self._on_sync_center_span,
            "params_changed": self._on_params_changed,
            "mode_changed": self._on_mode_changed,
            "generator_changed": self._on_generator_changed,
            "avg_changed": self._on_avg_changed,
            "toggle_waterfall": self._on_toggle_waterfall,
            "reset_holds": lambda *_: self.processor.reset_holds(),
            "capture_ref": lambda *_: self._notify("Эталон сохранён" if self.processor.capture_reference() else "Нет данных"),
            "clear_ref": lambda *_: self.processor.clear_reference(),
            "capture_cal": self._on_capture_cal,
            "clear_cal": self._on_clear_cal,
            "rescale_y": self._on_rescale_y,
            "save_ai_settings": self._on_save_ai_settings,
            "check_gemini_key": self._on_check_gemini_key,
            "apply_ai_preset": self._on_apply_ai_preset,
            "ask_gemini": self._on_ask_gemini,
        }

        self.top_bar = TopBar(self.themes, callbacks)
        self.controls = ControlPanel(callbacks)
        self.plot_view = PlotView(self.themes)
        self.dock = AnalysisDock(self.themes, callbacks)

        ports = list_serial_ports()
        with dpg.window(tag="main_window"):
            self.top_bar.build(ports, self.cfg.use_simulator, self.cfg.sidebar_theme)

            with dpg.group(horizontal=True):
                # Left: Authentic Arinst light/graphite tabbed control drawer (338px so all 5 tabs fit cleanly)
                with dpg.child_window(width=338, height=-24, border=True) as self.sidebar_container:
                    with dpg.tab_bar():
                        with dpg.tab(label="ВЧ/Ген."):
                            self.controls.build_rf_tab()
                        with dpg.tab(label="Частота"):
                            self.controls.build_freq_tab(get_all_presets(self.cfg))
                        with dpg.tab(label="Трассы"):
                            self.controls.build_traces_tab(self.cfg.avg_window, self.cfg.show_waterfall)
                        with dpg.tab(label="Маркеры"):
                            self.dock.build_metrics_tab()
                        with dpg.tab(label="AI/Отчёт"):
                            self.dock.build_ai_export_tab(self.cfg.gemini_api_key, self.cfg.gemini_model)

                # Right: Pure pitch-black Arinst oscilloscope plot & telemetry strips
                with dpg.child_window(width=-1, height=-24, border=False, no_scrollbar=True):
                    self.plot_view.build(show_waterfall=self.cfg.show_waterfall)

            with dpg.group(horizontal=True):
                self.status_text = dpg.add_text("Готово (режим Эмулятора)", color=COLORS["fg_dim"])

        self.apply_sidebar_theme(self.cfg.sidebar_theme)

        # Screenshot action modal & file save dialog
        with dpg.window(
            tag="screenshot_modal",
            label="Скриншот графика",
            modal=True,
            show=False,
            no_resize=True,
            width=360,
            height=130,
        ):
            dpg.add_text("Скриншот готов. Сохранить в файл или скопировать?")
            dpg.add_spacer(height=10)
            with dpg.group(horizontal=True):
                save_btn = dpg.add_button(label="Сохранить в папку...", callback=self._on_open_save_dialog)
                dpg.bind_item_theme(save_btn, self.themes["btn_accent"])
                dpg.add_button(label="Копировать в буфер", callback=self._on_copy_screenshot_clipboard)
                dpg.add_button(label="Закрыть", callback=lambda *_: dpg.configure_item("screenshot_modal", show=False))

        with dpg.file_dialog(
            tag="screenshot_file_dialog",
            directory_selector=False,
            show=False,
            callback=self._on_screenshot_file_selected,
            width=640,
            height=420,
            default_path=self.cfg.export_dir,
            default_filename="arinst_plot.png",
        ):
            dpg.add_file_extension(".png", color=COLORS["cyan_readout"])

        dpg.create_viewport(title="Arinst Spectrum Studio", width=1360, height=820, min_width=1024, min_height=640)
        dpg.setup_dearpygui()
        dpg.set_primary_window("main_window", True)
        self._sync_telemetry_without_frame()

    def apply_sidebar_theme(self, mode: str) -> None:
        """Apply 'light' (original Arinst) or 'dark' (neutral graphite) theme to left drawer."""
        assert self.controls is not None and self.dock is not None and self.top_bar is not None
        normalized = "dark" if mode == "dark" else "light"
        sb_theme = self.themes["sidebar_dark"] if normalized == "dark" else self.themes["sidebar_light"]
        card_theme = self.themes["card_dark"] if normalized == "dark" else self.themes["card_light"]
        dpg.bind_item_theme(self.sidebar_container, sb_theme)
        self.controls.apply_card_theme(card_theme)
        self.dock.apply_card_theme(card_theme)
        self.top_bar.set_theme_label(normalized)

    def _on_toggle_theme(self, *args) -> None:
        self.cfg.sidebar_theme = "dark" if self.cfg.sidebar_theme == "light" else "light"
        save_config(self.cfg)
        self.apply_sidebar_theme(self.cfg.sidebar_theme)

    def _notify(self, msg: str) -> None:
        try:
            self._status_queue.put_nowait(msg)
        except queue.Full:
            pass

    def _refresh_cached_scan_config(self) -> None:
        """Read scan parameters on the UI thread so the worker never touches Dear PyGui."""
        if self.controls is None:
            return
        start_hz = int(max(36.0, dpg.get_value(self.controls.start_mhz)) * 1_000_000)
        stop_hz = int(min(5990.0, dpg.get_value(self.controls.stop_mhz)) * 1_000_000)
        if stop_hz <= start_hz:
            stop_hz = start_hz + 1_000_000
        step_hz = int(max(1.0, dpg.get_value(self.controls.step_khz)) * 1_000)
        atten_db = float(dpg.get_value(self.controls.atten_db))
        mode = dpg.get_value(self.controls.mode_combo)
        tracking = mode != "Спектр (scn20)"
        cfg = ScanConfig(start_hz=start_hz, stop_hz=stop_hz, step_hz=step_hz, attenuation_db=atten_db, tracking=tracking)
        with self._config_lock:
            self._cached_scan_config = cfg

    def _sweep_worker(self) -> None:
        while not self._stop_event.is_set():
            if not (self._running or self._single_requested):
                time.sleep(0.03)
                continue
            self._single_requested = False
            try:
                if not self.device.is_connected():
                    time.sleep(0.1)
                    continue
                with self._config_lock:
                    cfg = self._cached_scan_config
                frame = self.device.scan(cfg)
                if self._frame_queue.full():
                    try:
                        self._frame_queue.get_nowait()
                    except queue.Empty:
                        pass
                self._frame_queue.put_nowait(frame)
            except Exception as exc:
                self._notify(f"Ошибка сканирования: {exc}")
                self._running = False
                time.sleep(0.2)

    def _sync_telemetry_without_frame(self) -> None:
        if self.controls is None or self.plot_view is None:
            return
        mode = str(dpg.get_value(self.controls.mode_combo))
        is_swr = mode == "КСВ / Return Loss"
        gen_active = bool(dpg.get_value(self.controls.gen_enable)) or mode != "Спектр (scn20)"
        self.plot_view.update_telemetry(
            mode_title=mode,
            gen_active=gen_active,
            gen_amp_dbm=float(dpg.get_value(self.controls.gen_amp_dbm)),
            is_calibrated=bool(self.last_traces.is_calibrated) if self.last_traces else False,
            start_mhz=float(dpg.get_value(self.controls.start_mhz)),
            stop_mhz=float(dpg.get_value(self.controls.stop_mhz)),
            step_khz=float(dpg.get_value(self.controls.step_khz)),
            atten_db=float(dpg.get_value(self.controls.atten_db)),
            y_min=float(dpg.get_value(self.controls.y_min)),
            y_max=float(dpg.get_value(self.controls.y_max)),
            elapsed_ms=self.last_elapsed_ms,
            point_count=len(self.last_traces.freqs_hz) if self.last_traces else 0,
            m1_mhz=float(dpg.get_value(self.plot_view.marker_m1)),
            m1_val=None,
            m2_mhz=float(dpg.get_value(self.plot_view.marker_m2)),
            m2_val=None,
            unit="КСВ" if is_swr else "дБм",
            bw3_str="—",
            q_str="—",
        )

    def _process_queues(self) -> None:
        assert self.controls is not None and self.plot_view is not None and self.dock is not None
        self._refresh_cached_scan_config()
        while not self._frame_queue.empty():
            frame = self._frame_queue.get_nowait()
            self.last_elapsed_ms = frame.elapsed_ms
            traces = self.processor.update(frame)
            self.last_traces = traces

            mode = dpg.get_value(self.controls.mode_combo)
            is_swr = mode == "КСВ / Return Loss"
            y_override = return_loss_to_swr(traces.live) if is_swr else None
            peaks = find_peaks(traces.freqs_hz, traces.live, count=5)

            y_min = float(dpg.get_value(self.controls.y_min))
            y_max = float(dpg.get_value(self.controls.y_max))
            self.plot_view.update(
                traces=traces,
                peaks=peaks,
                show_live=bool(dpg.get_value(self.controls.show_live)),
                show_max=bool(dpg.get_value(self.controls.show_max)),
                show_min=bool(dpg.get_value(self.controls.show_min)),
                show_avg=bool(dpg.get_value(self.controls.show_avg)),
                y_min=y_min,
                y_max=y_max,
                y_values_override=y_override,
            )
            self._update_metrics_panel(traces, peaks, y_override)

        while not self._ai_queue.empty():
            ai_text = self._ai_queue.get_nowait()
            self.last_ai_text = ai_text
            dpg.set_value(self.dock.ai_output, ai_text)
            dpg.configure_item(self.dock.ask_btn, enabled=True, label="Анализировать с Gemini")

        while not self._models_queue.empty():
            ok, models, msg = self._models_queue.get_nowait()
            dpg.set_value(self.dock.key_status_text, msg)
            dpg.configure_item(
                self.dock.key_status_text,
                color=COLORS["cyan_readout"] if ok else COLORS["status_red"],
            )
            if ok and models:
                selected = self.cfg.gemini_model if self.cfg.gemini_model in models else models[0]
                dpg.configure_item(self.dock.model_combo, items=models, default_value=selected)
                self.cfg.gemini_model = selected
                save_config(self.cfg)

        while not self._status_queue.empty():
            msg = self._status_queue.get_nowait()
            dpg.set_value(self.status_text, msg)

    def _update_metrics_panel(self, traces: ProcessedTraces, peaks, swr_vals: np.ndarray | None) -> None:
        assert self.dock is not None and self.plot_view is not None and self.controls is not None
        m1_mhz = float(dpg.get_value(self.plot_view.marker_m1))
        m2_mhz = float(dpg.get_value(self.plot_view.marker_m2))
        freqs_mhz = traces.freqs_hz / 1e6
        arr = swr_vals if swr_vals is not None else traces.live

        m1_val = float(np.interp(m1_mhz, freqs_mhz, arr))
        m2_val = float(np.interp(m2_mhz, freqs_mhz, arr))
        if swr_vals is not None:
            unit = "КСВ"
        elif traces.is_calibrated:
            unit = "дБ"
        else:
            unit = "дБм"

        fm = measure_filter_metrics(traces.freqs_hz, traces.live)
        bw3 = f"{fm.bw_3db_hz / 1e6:.2f} МГц" if fm.bw_3db_hz else "—"
        bw6 = f"{fm.bw_6db_hz / 1e6:.2f} МГц" if fm.bw_6db_hz else "—"
        q_str = f"{fm.q_factor:.1f}" if fm.q_factor else "—"

        values = {
            "Mkr 1": f"{m1_mhz:.2f} МГц | {m1_val:.2f} {unit}",
            "Mkr 2": f"{m2_mhz:.2f} МГц | {m2_val:.2f} {unit}",
            "Delta": f"{m2_mhz - m1_mhz:+.2f} МГц | {m2_val - m1_val:+.2f}",
            "BW -3 dB": bw3,
            "BW -6 dB": bw6,
            "Q-фактор": q_str,
            "Нормализация": "0 дБ (ДА)" if traces.is_calibrated else "Нет",
            "Развёртка": f"{self.last_elapsed_ms} мс ({len(traces.freqs_hz)} тчк)",
        }
        for key, text in values.items():
            if key in self.dock.metrics_cells:
                dpg.set_value(self.dock.metrics_cells[key], text)

        mode = str(dpg.get_value(self.controls.mode_combo))
        gen_active = bool(dpg.get_value(self.controls.gen_enable)) or mode != "Спектр (scn20)"
        self.plot_view.update_telemetry(
            mode_title=mode,
            gen_active=gen_active,
            gen_amp_dbm=float(dpg.get_value(self.controls.gen_amp_dbm)),
            is_calibrated=traces.is_calibrated,
            start_mhz=float(dpg.get_value(self.controls.start_mhz)),
            stop_mhz=float(dpg.get_value(self.controls.stop_mhz)),
            step_khz=float(dpg.get_value(self.controls.step_khz)),
            atten_db=float(dpg.get_value(self.controls.atten_db)),
            y_min=float(dpg.get_value(self.controls.y_min)),
            y_max=float(dpg.get_value(self.controls.y_max)),
            elapsed_ms=self.last_elapsed_ms,
            point_count=len(traces.freqs_hz),
            m1_mhz=m1_mhz,
            m1_val=m1_val,
            m2_mhz=m2_mhz,
            m2_val=m2_val,
            unit=unit,
            bw3_str=bw3,
            q_str=q_str,
        )

        for i, (f_cell, a_cell) in enumerate(self.dock.peak_cells):
            if i < len(peaks):
                dpg.set_value(f_cell, f"{peaks[i].freq_hz / 1e6:.3f}")
                dpg.set_value(a_cell, f"{peaks[i].amplitude_dbm:.1f}")
            else:
                dpg.set_value(f_cell, "—")
                dpg.set_value(a_cell, "—")

    # --- UI Callbacks ---
    def _on_refresh_ports(self, *args) -> None:
        assert self.top_bar is not None
        ports = list_serial_ports() or ["(нет портов)"]
        dpg.configure_item(self.top_bar.port_combo, items=ports, default_value=ports[0])

    def _on_connect(self, *args) -> None:
        assert self.top_bar is not None
        if dpg.get_value(self.top_bar.demo_checkbox):
            self.sim_device.connect("SIMULATOR")
            self.device = self.sim_device
            self.top_bar.set_connection_label("USB: Эмулятор", ok=True)
            self._notify("Подключён встроенный эмулятор")
            return
        port = dpg.get_value(self.top_bar.port_combo)
        try:
            self.serial_device.connect(port)
            self.device = self.serial_device
            self.cfg.last_port = port
            save_config(self.cfg)
            self.top_bar.set_connection_label(f"USB: {port}", ok=True)
            self._notify(f"Подключён Arinst на {port}")
        except Exception as exc:
            self.top_bar.set_connection_label("USB: Ошибка", ok=False)
            self._notify(f"Ошибка подключения: {exc}")

    def _on_toggle_simulator(self, sender, app_data) -> None:
        assert self.top_bar is not None
        use_sim = bool(app_data)
        self.cfg.use_simulator = use_sim
        save_config(self.cfg)
        if use_sim:
            self.serial_device.disconnect()
            self.sim_device.connect("SIMULATOR")
            self.device = self.sim_device
            self.top_bar.set_connection_label("USB: Эмулятор", ok=True)
            self._notify("Включён режим эмулятора")
        else:
            self.device = self.serial_device
            self.top_bar.set_connection_label("USB: Выберите порт", ok=False)
            self._notify("Режим реального прибора (выберите порт и нажмите Подключить)")

    def _on_change_scenario(self, sender, app_data) -> None:
        self.sim_device.set_scenario(str(app_data))
        self.processor.reset_holds()

    def _on_toggle_run(self, *args) -> None:
        assert self.top_bar is not None
        self._running = not self._running
        self.top_bar.set_running_state(self._running)
        if self._running:
            self._notify("Сканирование запущено")
        else:
            self._notify("Сканирование остановлено")

    def _on_single_scan(self, *args) -> None:
        self._single_requested = True

    def _on_apply_preset(self, sender, app_data) -> None:
        assert self.controls is not None and self.plot_view is not None
        all_presets = get_all_presets(self.cfg)
        if app_data not in all_presets:
            return
        s_hz, e_hz, step_hz = all_presets[app_data]
        s_mhz, e_mhz = s_hz / 1e6, e_hz / 1e6
        dpg.set_value(self.controls.start_mhz, s_mhz)
        dpg.set_value(self.controls.stop_mhz, e_mhz)
        dpg.set_value(self.controls.center_mhz, 0.5 * (s_mhz + e_mhz))
        dpg.set_value(self.controls.span_mhz, e_mhz - s_mhz)
        dpg.set_value(self.controls.step_khz, step_hz / 1e3)
        dpg.set_value(self.plot_view.marker_m1, s_mhz + 0.35 * (e_mhz - s_mhz))
        dpg.set_value(self.plot_view.marker_m2, s_mhz + 0.65 * (e_mhz - s_mhz))
        dpg.fit_axis_data(self.plot_view.x_axis)
        self._sync_telemetry_without_frame()

    def _on_save_custom_preset(self, *args) -> None:
        assert self.controls is not None
        name = dpg.get_value(self.controls.custom_preset_name).strip()
        if not name:
            self._notify("Введите название диапазона перед сохранением")
            return
        cfg = self._refresh_and_get_scan_config()
        self.cfg.custom_presets[name] = [cfg.start_hz, cfg.stop_hz, cfg.step_hz]
        save_config(self.cfg)
        keys = list(get_all_presets(self.cfg).keys())
        dpg.configure_item(self.controls.preset_combo, items=keys, default_value=name)
        dpg.set_value(self.controls.custom_preset_name, "")
        self._notify(f"Диапазон «{name}» сохранён")

    def _on_delete_custom_preset(self, *args) -> None:
        assert self.controls is not None
        current = dpg.get_value(self.controls.preset_combo)
        if current in self.cfg.custom_presets:
            del self.cfg.custom_presets[current]
            save_config(self.cfg)
            keys = list(get_all_presets(self.cfg).keys())
            dpg.configure_item(self.controls.preset_combo, items=keys, default_value=keys[0])
            self._notify(f"Диапазон «{current}» удалён")
        else:
            self._notify("Встроенные диапазоны удалить нельзя")

    def _refresh_and_get_scan_config(self) -> ScanConfig:
        self._refresh_cached_scan_config()
        with self._config_lock:
            return self._cached_scan_config

    def _on_sync_start_stop(self, *args) -> None:
        assert self.controls is not None
        s = float(dpg.get_value(self.controls.start_mhz))
        e = float(dpg.get_value(self.controls.stop_mhz))
        if e > s:
            dpg.set_value(self.controls.center_mhz, 0.5 * (s + e))
            dpg.set_value(self.controls.span_mhz, e - s)
        self._sync_telemetry_without_frame()

    def _on_sync_center_span(self, *args) -> None:
        assert self.controls is not None
        c = float(dpg.get_value(self.controls.center_mhz))
        sp = max(0.1, float(dpg.get_value(self.controls.span_mhz)))
        dpg.set_value(self.controls.start_mhz, max(36.0, c - 0.5 * sp))
        dpg.set_value(self.controls.stop_mhz, min(5990.0, c + 0.5 * sp))
        self._sync_telemetry_without_frame()

    def _on_params_changed(self, *args) -> None:
        self._sync_telemetry_without_frame()

    def _on_mode_changed(self, sender, app_data) -> None:
        assert self.controls is not None and self.plot_view is not None
        if app_data == "КСВ / Return Loss":
            dpg.set_value(self.controls.y_min, 1.0)
            dpg.set_value(self.controls.y_max, 5.0)
            self.sim_device.set_scenario("antenna_swr")
        elif app_data == "S21 / АЧХ (scn22)":
            dpg.set_value(self.controls.y_min, -80.0)
            dpg.set_value(self.controls.y_max, 5.0)
            self.sim_device.set_scenario("bandpass_filter")
        else:
            dpg.set_value(self.controls.y_min, -105.0)
            dpg.set_value(self.controls.y_max, 0.0)
            self.sim_device.set_scenario("spectrum")
        self._on_rescale_y()

    def _on_generator_changed(self, *args) -> None:
        assert self.controls is not None
        enabled = bool(dpg.get_value(self.controls.gen_enable))
        freq_hz = int(float(dpg.get_value(self.controls.gen_freq_mhz)) * 1_000_000)
        amp_dbm = float(dpg.get_value(self.controls.gen_amp_dbm))
        try:
            self.device.set_generator(enabled, freq_hz, amp_dbm)
            self._sync_telemetry_without_frame()
        except Exception as exc:
            self._notify(f"Ошибка генератора: {exc}")

    def _on_capture_cal(self, *args) -> None:
        ok = self.processor.capture_thru_calibration()
        self._notify("Калибровка 0 дБ выполнена" if ok else "Нет данных для калибровки")
        self._sync_telemetry_without_frame()

    def _on_clear_cal(self, *args) -> None:
        self.processor.clear_calibration()
        self._notify("Нормализация сброшена")
        self._sync_telemetry_without_frame()

    def _on_avg_changed(self, sender, app_data) -> None:
        self.processor.set_avg_window(int(app_data))
        self.cfg.avg_window = int(app_data)
        save_config(self.cfg)

    def _on_toggle_waterfall(self, sender, app_data) -> None:
        assert self.plot_view is not None
        show = bool(app_data)
        self.cfg.show_waterfall = show
        save_config(self.cfg)
        self.plot_view.set_waterfall_visible(show)

    def _on_rescale_y(self, *args) -> None:
        assert self.controls is not None and self.plot_view is not None
        y_min = float(dpg.get_value(self.controls.y_min))
        y_max = float(dpg.get_value(self.controls.y_max))
        if y_max > y_min:
            dpg.set_axis_limits(self.plot_view.y_axis, y_min, y_max)
        self._sync_telemetry_without_frame()

    def _build_current_png(self, output_path: Path | None = None) -> bytes | None:
        assert self.controls is not None
        if self.last_traces is None:
            self._notify("Сначала выполните хотя бы один скан")
            return None
        t = self.last_traces
        traces_dict: dict[str, np.ndarray] = {}
        if t.reference is not None:
            traces_dict["Reference"] = t.reference
        if dpg.get_value(self.controls.show_min):
            traces_dict["Min Hold"] = t.min_hold
        if dpg.get_value(self.controls.show_max):
            traces_dict["Max Hold"] = t.max_hold
        traces_dict["Live"] = t.live
        peaks = find_peaks(t.freqs_hz, t.live, count=5)
        return render_clean_plot_png(
            freqs_hz=t.freqs_hz,
            traces=traces_dict,
            markers=peaks,
            title=f"Arinst SSA-TG LC R2 — {dpg.get_value(self.controls.mode_combo)}",
            y_min=float(dpg.get_value(self.controls.y_min)),
            y_max=float(dpg.get_value(self.controls.y_max)),
            output_path=output_path,
        )

    def _on_screenshot(self, *args) -> None:
        png_bytes = self._build_current_png()
        if png_bytes is None:
            return
        self._pending_screenshot_png = png_bytes
        dpg.configure_item("screenshot_modal", show=True)

    def _on_open_save_dialog(self, *args) -> None:
        dpg.configure_item("screenshot_modal", show=False)
        Path(self.cfg.export_dir).mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        dpg.configure_item(
            "screenshot_file_dialog",
            default_path=self.cfg.export_dir,
            default_filename=f"arinst_{ts}.png",
            show=True,
        )

    def _on_screenshot_file_selected(self, sender, app_data) -> None:
        if not self._pending_screenshot_png:
            return
        file_path_str = app_data.get("file_path_name") if isinstance(app_data, dict) else None
        if not file_path_str:
            return
        out_path = Path(file_path_str)
        if out_path.suffix.lower() != ".png":
            out_path = out_path.with_suffix(".png")
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(self._pending_screenshot_png)
        self.last_screenshot_path = out_path
        self.cfg.export_dir = str(out_path.parent)
        save_config(self.cfg)
        self._notify(f"Скриншот сохранён: {out_path}")

    def _on_copy_screenshot_clipboard(self, *args) -> None:
        if not self._pending_screenshot_png:
            return
        copied = copy_png_to_clipboard(self._pending_screenshot_png)
        dpg.configure_item("screenshot_modal", show=False)
        self._notify("Скриншот скопирован в буфер" if copied else "Не удалось скопировать в буфер (используйте Сохранить)")

    def _on_export_csv(self, *args) -> None:
        if self.last_traces is None:
            self._notify("Нет данных для экспорта")
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = Path(self.cfg.export_dir) / f"arinst_{ts}.csv"
        t = self.last_traces
        export_csv(out_path, t.freqs_hz, {"Live": t.live, "MaxHold": t.max_hold, "MinHold": t.min_hold, "Avg": t.averaged})
        self._notify(f"CSV сохранён: {out_path}")

    def _on_export_report(self, *args) -> None:
        assert self.dock is not None and self.controls is not None
        if self.last_traces is None:
            self._notify("Нет данных для отчёта")
            return
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        shot_path = Path(self.cfg.export_dir) / f"arinst_{ts}.png"
        self._build_current_png(output_path=shot_path)
        md_path = Path(self.cfg.export_dir) / f"report_{ts}.md"
        t = self.last_traces
        fm = measure_filter_metrics(t.freqs_hz, t.live)
        metrics = {
            "Пик": f"{fm.peak_db:.2f} дБм @ {fm.center_freq_hz / 1e6:.2f} МГц",
            "Полоса -3 дБ": f"{fm.bw_3db_hz / 1e6:.2f} МГц" if fm.bw_3db_hz else "—",
            "Добротность Q": f"{fm.q_factor:.1f}" if fm.q_factor else "—",
        }
        summary = f"{t.freqs_hz[0]/1e6:.2f}–{t.freqs_hz[-1]/1e6:.2f} МГц, {len(t.freqs_hz)} точек"
        export_markdown_report(
            md_path,
            title="Лабораторный отчёт Arinst SSA-TG LC R2",
            scan_summary=summary,
            metrics=metrics,
            ai_analysis=self.last_ai_text or dpg.get_value(self.dock.ai_output),
            screenshot_path=shot_path,
        )
        self._notify(f"Отчёт сохранён: {md_path}")

    def _on_save_ai_settings(self, *args) -> None:
        assert self.dock is not None
        self.cfg.gemini_api_key = dpg.get_value(self.dock.api_key_input).strip()
        self.cfg.gemini_model = dpg.get_value(self.dock.model_combo)
        save_config(self.cfg)

    def _on_check_gemini_key(self, *args) -> None:
        assert self.dock is not None
        self._on_save_ai_settings()
        key = self.cfg.gemini_api_key
        dpg.set_value(self.dock.key_status_text, "Проверка ключа и загрузка моделей...")

        def _worker() -> None:
            try:
                models = list_gemini_models(key)
                self._models_queue.put((True, models, f"Ключ OK (моделей: {len(models)})"))
            except Exception as exc:
                self._models_queue.put((False, [], f"Ошибка: {exc}"[:65]))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_apply_ai_preset(self, sender, app_data, user_data) -> None:
        assert self.dock is not None
        if user_data in PRESET_PROMPTS:
            dpg.set_value(self.dock.prompt_input, PRESET_PROMPTS[user_data])

    def _on_ask_gemini(self, *args) -> None:
        assert self.dock is not None
        self._on_save_ai_settings()
        png_bytes = self._build_current_png()
        if png_bytes is None:
            return
        prompt = dpg.get_value(self.dock.prompt_input)
        summary = self.dock.get_metrics_summary_text()
        dpg.configure_item(self.dock.ask_btn, enabled=False, label="Gemini думает...")
        dpg.set_value(self.dock.ai_output, "Отправка графика и данных в Gemini...")

        def _worker() -> None:
            try:
                ans = analyze_spectrum_with_gemini(
                    api_key=self.cfg.gemini_api_key,
                    prompt=prompt,
                    metrics_summary=summary,
                    image_png_bytes=png_bytes,
                    model=self.cfg.gemini_model,
                )
            except Exception as exc:
                ans = f"Ошибка: {exc}"
            self._ai_queue.put(ans)

        threading.Thread(target=_worker, daemon=True).start()

    def start_worker(self) -> None:
        if self._worker_thread is None or not self._worker_thread.is_alive():
            self._stop_event.clear()
            self._worker_thread = threading.Thread(target=self._sweep_worker, daemon=True)
            self._worker_thread.start()

    def shutdown(self) -> None:
        self._stop_event.set()
        self.serial_device.disconnect()
        if dpg.is_dearpygui_running():
            dpg.stop_dearpygui()
        dpg.destroy_context()

    def run(self) -> None:
        self.build_ui()
        self.start_worker()
        self._single_requested = True
        dpg.show_viewport()
        try:
            while dpg.is_dearpygui_running():
                self._process_queues()
                dpg.render_dearpygui_frame()
        finally:
            self.shutdown()


def main() -> None:
    import faulthandler
    import traceback

    log_dir = Path.home() / ".config" / "arinst_studio"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = (log_dir / "crash.log").open("w", encoding="utf-8")
    faulthandler.enable(file=log_file)
    try:
        ArinstStudioApp().run()
    except Exception:
        traceback.print_exc(file=log_file)
        traceback.print_exc()
        raise
    finally:
        log_file.close()


if __name__ == "__main__":
    main()
