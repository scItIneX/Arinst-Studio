"""Left-hand Arinst control drawer: Generator & RF path, Frequency, Traces & Calibration."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Callable, Iterator
import dearpygui.dearpygui as dpg

from arinst_studio.config import BAND_PRESETS


class ControlPanel:
    """Renders original-Arinst grouped parameter blocks in the left drawer."""

    def __init__(self, callbacks: dict[str, Callable]) -> None:
        self.cb = callbacks
        self.card_containers: list[int | str] = []

        self.preset_combo: int | str = 0
        self.custom_preset_name: int | str = 0
        self.start_mhz: int | str = 0
        self.stop_mhz: int | str = 0
        self.center_mhz: int | str = 0
        self.span_mhz: int | str = 0
        self.step_khz: int | str = 0
        self.atten_db: int | str = 0
        self.mode_combo: int | str = 0
        self.gen_enable: int | str = 0
        self.gen_freq_mhz: int | str = 0
        self.gen_amp_dbm: int | str = 0
        self.show_live: int | str = 0
        self.show_max: int | str = 0
        self.show_min: int | str = 0
        self.show_avg: int | str = 0
        self.avg_window: int | str = 0
        self.show_waterfall: int | str = 0
        self.y_min: int | str = 0
        self.y_max: int | str = 0

    @contextmanager
    def _begin_card(self, height: int) -> Iterator[int | str]:
        with dpg.child_window(height=height, width=-1, border=True, no_scrollbar=True) as card:
            self.card_containers.append(card)
            yield card

    def build_rf_tab(self) -> None:
        """Build Generator, RF Path, Mode, and Normalization tab (matches original Generator drawer)."""
        with self._begin_card(height=74):
            self.gen_enable = dpg.add_checkbox(
                label="Генератор (трекинг / CW)",
                default_value=False,
                callback=self.cb["generator_changed"],
            )
            self.gen_freq_mhz = dpg.add_input_float(
                label="Частота CW (МГц)",
                default_value=2440.0,
                step=10.0,
                format="%.3f",
                width=132,
                callback=self.cb["generator_changed"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=62):
            dpg.add_text("Режим измерения:")
            self.mode_combo = dpg.add_combo(
                items=["Спектр (scn20)", "S21 / АЧХ (scn22)", "КСВ / Return Loss"],
                default_value="Спектр (scn20)",
                width=-1,
                callback=self.cb["mode_changed"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=58):
            dpg.add_text("Входной аттенюатор (дБ):")
            self.atten_db = dpg.add_slider_float(
                default_value=0.0,
                min_value=-30.0,
                max_value=0.0,
                width=-1,
                format="%.0f дБ",
                callback=self.cb["params_changed"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=58):
            dpg.add_text("Мощность генератора (дБм):")
            self.gen_amp_dbm = dpg.add_slider_float(
                default_value=-20.0,
                min_value=-25.0,
                max_value=-15.0,
                width=-1,
                format="%.1f дБм",
                callback=self.cb["generator_changed"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=68):
            dpg.add_text("Нормализация S21 / калибровка:")
            with dpg.group(horizontal=True):
                dpg.add_button(label="Калибровка 0 дБ", width=132, callback=self.cb["capture_cal"])
                dpg.add_button(label="Сброс норм.", width=132, callback=self.cb["clear_cal"])

        dpg.add_spacer(height=4)
        with self._begin_card(height=90):
            dpg.add_text("Шкала амплитуды (Y):")
            self.y_max = dpg.add_input_float(
                label="Опорный ур. (дБм)",
                default_value=0.0,
                step=5.0,
                format="%.0f",
                width=120,
                callback=self.cb["rescale_y"],
            )
            self.y_min = dpg.add_input_float(
                label="Минимум (дБм)",
                default_value=-105.0,
                step=5.0,
                format="%.0f",
                width=120,
                callback=self.cb["rescale_y"],
            )

    def build_freq_tab(self, presets: dict[str, tuple[int, int, int]] | None = None) -> None:
        """Build frequency range, presets, center/span, and sweep step controls."""
        preset_keys = list((presets or BAND_PRESETS).keys())

        with self._begin_card(height=96):
            dpg.add_text("Быстрый выбор диапазона:")
            self.preset_combo = dpg.add_combo(
                items=preset_keys,
                default_value="Wi-Fi 2.4 GHz" if "Wi-Fi 2.4 GHz" in preset_keys else preset_keys[0],
                width=-1,
                callback=self.cb["apply_preset"],
            )
            with dpg.group(horizontal=True):
                self.custom_preset_name = dpg.add_input_text(hint="Свой пресет...", width=148)
                dpg.add_button(label="Сохр.", width=56, callback=self.cb["save_custom_preset"])
                dpg.add_button(label="Удал.", width=56, callback=self.cb["delete_custom_preset"])

        dpg.add_spacer(height=4)
        with self._begin_card(height=76):
            self.start_mhz = dpg.add_input_float(
                label="Старт (МГц)",
                default_value=2400.0,
                step=10.0,
                format="%.3f",
                width=142,
                callback=self.cb["sync_from_start_stop"],
            )
            self.stop_mhz = dpg.add_input_float(
                label="Стоп (МГц)",
                default_value=2500.0,
                step=10.0,
                format="%.3f",
                width=142,
                callback=self.cb["sync_from_start_stop"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=104):
            self.center_mhz = dpg.add_input_float(
                label="Центр (МГц)",
                default_value=2450.0,
                step=10.0,
                format="%.3f",
                width=142,
                callback=self.cb["sync_from_center_span"],
            )
            self.span_mhz = dpg.add_input_float(
                label="Полоса (МГц)",
                default_value=100.0,
                step=10.0,
                format="%.3f",
                width=142,
                callback=self.cb["sync_from_center_span"],
            )
            self.step_khz = dpg.add_input_float(
                label="Шаг (кГц)",
                default_value=500.0,
                step=50.0,
                format="%.1f",
                width=142,
                callback=self.cb["params_changed"],
            )

    def build_traces_tab(self, avg_window: int = 4, show_waterfall: bool = False) -> None:
        """Build trace visibility, averaging window, hold reset, reference, and waterfall toggle."""
        with self._begin_card(height=96):
            dpg.add_text("Отображаемые кривые:")
            with dpg.group(horizontal=True):
                self.show_live = dpg.add_checkbox(label="Live", default_value=True)
                self.show_max = dpg.add_checkbox(label="Max", default_value=True)
                self.show_min = dpg.add_checkbox(label="Min", default_value=False)
                self.show_avg = dpg.add_checkbox(label="Avg", default_value=False)
            self.avg_window = dpg.add_slider_int(
                label="Окно Avg",
                default_value=avg_window,
                min_value=2,
                max_value=16,
                width=175,
                callback=self.cb["avg_changed"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=46):
            self.show_waterfall = dpg.add_checkbox(
                label="Показать водопад (спектрограмму)",
                default_value=show_waterfall,
                callback=self.cb["toggle_waterfall"],
            )

        dpg.add_spacer(height=4)
        with self._begin_card(height=70):
            dpg.add_text("Операции с кривыми:")
            with dpg.group(horizontal=True):
                dpg.add_button(label="Сброс Hold", callback=self.cb["reset_holds"])
                dpg.add_button(label="Эталон (Ref)", callback=self.cb["capture_ref"])
                dpg.add_button(label="Убрать Ref", callback=self.cb["clear_ref"])

    def apply_card_theme(self, card_theme: int | str) -> None:
        for card in self.card_containers:
            dpg.bind_item_theme(card, card_theme)
