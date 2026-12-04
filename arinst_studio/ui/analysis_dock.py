"""Left-drawer Markers/Peaks tables, Export actions, and Gemini AI assistant."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Callable, Iterator
import dearpygui.dearpygui as dpg

from arinst_studio.ai.gemini_client import PRESET_PROMPTS
from arinst_studio.theme import COLORS


class AnalysisDock:
    """Renders fixed-height markers/peaks tables, report exports, and Gemini AI."""

    def __init__(self, themes: dict, callbacks: dict[str, Callable]) -> None:
        self.themes = themes
        self.cb = callbacks
        self.card_containers: list[int | str] = []
        self.metrics_cells: dict[str, int | str] = {}
        self.peak_cells: list[tuple[int | str, int | str]] = []
        self.api_key_input: int | str = 0
        self.key_status_text: int | str = 0
        self.model_combo: int | str = 0
        self.prompt_input: int | str = 0
        self.ask_btn: int | str = 0
        self.ai_output: int | str = 0

    @contextmanager
    def _begin_card(self, height: int) -> Iterator[int | str]:
        with dpg.child_window(height=height, width=-1, border=True, no_scrollbar=True) as card:
            self.card_containers.append(card)
            yield card

    def build_metrics_tab(self) -> None:
        """Build fixed-row tables for markers, filter metrics, and top-5 peaks."""
        dpg.add_text("Маркеры и параметры тракта:")
        with dpg.table(
            header_row=True,
            borders_innerH=True,
            borders_outerH=True,
            borders_innerV=True,
            borders_outerV=True,
        ):
            dpg.add_table_column(label="Параметр", width_fixed=True, init_width_or_weight=108)
            dpg.add_table_column(label="Значение")
            for key in ("Mkr 1", "Mkr 2", "Delta", "BW -3 dB", "BW -6 dB", "Q-фактор", "Нормализация", "Развёртка"):
                with dpg.table_row():
                    dpg.add_text(key)
                    self.metrics_cells[key] = dpg.add_text("—")

        dpg.add_spacer(height=6)
        dpg.add_text("Топ-5 пиков сигнала:")
        with dpg.table(
            header_row=True,
            borders_innerH=True,
            borders_outerH=True,
            borders_innerV=True,
            borders_outerV=True,
        ):
            dpg.add_table_column(label="#", width_fixed=True, init_width_or_weight=28)
            dpg.add_table_column(label="Частота (МГц)")
            dpg.add_table_column(label="Уровень (дБм)")
            self.peak_cells.clear()
            for idx in range(1, 6):
                with dpg.table_row():
                    dpg.add_text(f"P{idx}")
                    f_cell = dpg.add_text("—")
                    a_cell = dpg.add_text("—")
                    self.peak_cells.append((f_cell, a_cell))

    def build_ai_export_tab(self, api_key: str, model: str) -> None:
        """Build file export buttons and Gemini AI assistant."""
        with self._begin_card(height=68):
            dpg.add_text("Экспорт данных и отчёта:")
            with dpg.group(horizontal=True):
                dpg.add_button(label="PNG", width=76, callback=self.cb["screenshot"])
                dpg.add_button(label="CSV", width=76, callback=self.cb["export_csv"])
                dpg.add_button(label="Отчёт MD", width=108, callback=self.cb["export_report"])

        dpg.add_spacer(height=4)
        models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-pro"]
        default_model = model if model in models else "gemini-3.5-flash-lite"

        with self._begin_card(height=106):
            dpg.add_text("Gemini AI (ключ и модель):")
            with dpg.group(horizontal=True):
                self.api_key_input = dpg.add_input_text(
                    hint="Gemini API Key",
                    default_value=api_key,
                    password=True,
                    width=176,
                    callback=self.cb["save_ai_settings"],
                )
                dpg.add_button(label="Проверить", width=86, callback=self.cb["check_gemini_key"])
            self.key_status_text = dpg.add_text(
                "Ключ сохранён" if api_key else "Введите ключ и нажмите Проверить",
            )
            self.model_combo = dpg.add_combo(
                label="Модель",
                items=models,
                default_value=default_model,
                width=192,
                callback=self.cb["save_ai_settings"],
            )

        dpg.add_spacer(height=4)
        dpg.add_text("Быстрые шаблоны анализа:")
        for preset_name in PRESET_PROMPTS:
            dpg.add_button(
                label=preset_name,
                width=-1,
                user_data=preset_name,
                callback=self.cb["apply_ai_preset"],
            )

        self.prompt_input = dpg.add_input_text(
            multiline=True,
            height=72,
            width=-1,
            default_value=PRESET_PROMPTS["Анализ АЧХ фильтра"],
        )
        self.ask_btn = dpg.add_button(label="Анализировать с Gemini", width=-1, callback=self.cb["ask_gemini"])
        dpg.bind_item_theme(self.ask_btn, self.themes["btn_accent"])

        dpg.add_spacer(height=4)
        dpg.add_text("Ответ Gemini:")
        with dpg.child_window(height=-1, border=True) as output_box:
            self.card_containers.append(output_box)
            self.ai_output = dpg.add_text(
                "Нажмите «Анализировать с Gemini», чтобы отправить график и точные числа.",
                wrap=255,
            )

    def apply_card_theme(self, card_theme: int | str) -> None:
        for card in self.card_containers:
            dpg.bind_item_theme(card, card_theme)

    def get_metrics_summary_text(self) -> str:
        """Build a plain-text summary of current metrics and peaks for Gemini & reports."""
        lines = [f"{k}: {dpg.get_value(cell)}" for k, cell in self.metrics_cells.items()]
        for i, (f_cell, a_cell) in enumerate(self.peak_cells, 1):
            f_val = dpg.get_value(f_cell)
            a_val = dpg.get_value(a_cell)
            if f_val != "—":
                lines.append(f"Peak P{i}: {f_val} MHz @ {a_val} dBm")
        return "\n".join(lines)
