"""Top instrument header bar: title, sidebar theme toggle, USB/emulator controls, screenshot & Run/Stop."""

from __future__ import annotations

from typing import Callable
import dearpygui.dearpygui as dpg

from arinst_studio.device.simulator import SimulatorDevice
from arinst_studio.theme import COLORS


class TopBar:
    """Renders the compact 44px dark instrument header bar."""

    def __init__(self, themes: dict, callbacks: dict[str, Callable]) -> None:
        self.themes = themes
        self.cb = callbacks
        self.port_combo: int | str = 0
        self.demo_checkbox: int | str = 0
        self.scenario_combo: int | str = 0
        self.run_btn: int | str = 0
        self.theme_btn: int | str = 0
        self.conn_badge: int | str = 0

    def build(self, ports: list[str], use_simulator: bool, sidebar_theme: str = "light") -> None:
        theme_label = "Тема: Оригинал" if sidebar_theme == "light" else "Тема: Графит"
        conn_label = "USB: Эмулятор" if use_simulator else "USB: Не подключён"

        with dpg.child_window(height=44, no_scrollbar=True, border=True):
            with dpg.group(horizontal=True):
                dpg.add_text("Arinst SSA-TG LC R2", color=COLORS["fg_light"])
                dpg.add_spacer(width=8)

                self.theme_btn = dpg.add_button(
                    label=theme_label,
                    width=118,
                    callback=self.cb["toggle_theme"],
                )
                dpg.add_spacer(width=6)

                dpg.add_text("Порт:", color=COLORS["fg_dim"])
                self.port_combo = dpg.add_combo(
                    items=ports or ["(нет портов)"],
                    default_value=ports[0] if ports else "(нет портов)",
                    width=150,
                )
                dpg.add_button(label="Обновить", callback=self.cb["refresh_ports"])
                dpg.add_button(label="Подключить", callback=self.cb["connect"])
                dpg.add_spacer(width=6)

                self.demo_checkbox = dpg.add_checkbox(
                    label="Эмулятор",
                    default_value=use_simulator,
                    callback=self.cb["toggle_simulator"],
                )
                self.scenario_combo = dpg.add_combo(
                    items=list(SimulatorDevice.SCENARIOS),
                    default_value="spectrum",
                    width=124,
                    callback=self.cb["change_scenario"],
                )
                dpg.add_spacer(width=8)

                self.conn_badge = dpg.add_text(conn_label, color=COLORS["cyan_readout"])
                dpg.add_spacer(width=10)

                dpg.add_button(label="Скриншот", callback=self.cb["screenshot"])
                dpg.add_button(label="1x Скан", callback=self.cb["single_scan"])

                self.run_btn = dpg.add_button(label="Пуск", width=84, callback=self.cb["toggle_run"])
                dpg.bind_item_theme(self.run_btn, self.themes["btn_run"])

    def set_running_state(self, running: bool) -> None:
        if running:
            dpg.configure_item(self.run_btn, label="Стоп")
            dpg.bind_item_theme(self.run_btn, self.themes["btn_stop_light"])
        else:
            dpg.configure_item(self.run_btn, label="Пуск")
            dpg.bind_item_theme(self.run_btn, self.themes["btn_run"])

    def set_theme_label(self, sidebar_theme: str) -> None:
        dpg.configure_item(
            self.theme_btn,
            label="Тема: Оригинал" if sidebar_theme == "light" else "Тема: Графит",
        )

    def set_connection_label(self, text: str, ok: bool = True) -> None:
        dpg.set_value(self.conn_badge, text)
        dpg.configure_item(
            self.conn_badge,
            color=COLORS["cyan_readout"] if ok else COLORS["status_red"],
        )
