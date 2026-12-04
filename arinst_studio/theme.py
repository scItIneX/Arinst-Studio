"""Authentic Arinst SSA-TG LC R2 benchtop theme tokens, dual sidebar palettes, and font loader."""

from __future__ import annotations

from pathlib import Path
import platform
import dearpygui.dearpygui as dpg


# Core oscilloscope & dark instrument shell tokens
COLORS = {
    "canvas_black": (0, 0, 0, 255),             # #000000 pure oscilloscope canvas
    "header_bg": (24, 26, 30, 255),             # #181A1E top instrument header
    "header_surface": (38, 42, 48, 255),        # #262A30 top-bar inputs & buttons
    "header_hover": (52, 57, 65, 255),          # #343941 top-bar hover
    "header_border": (58, 63, 72, 255),         # #3A3F48 subtle divider
    "plot_grid": (74, 78, 84, 255),             # #4A4E54 neutral oscilloscope graticule
    "plot_border": (92, 96, 102, 255),          # #5C6066 graticule border
    "plot_tick": (145, 152, 161, 255),          # #9198A1 tick marks
    "fg_light": (238, 242, 246, 255),           # #EEF2F6 primary text on dark canvas
    "fg_dim": (162, 171, 184, 255),             # #A2ABB8 secondary labels on dark canvas
    "cyan_readout": (41, 182, 246, 255),        # #29B6F6 Start/Center/Stop cyan digits
    "trace_yellow": (255, 230, 0, 255),         # #FFE600 live RF trace
    "trace_cyan": (0, 184, 255, 255),           # #00B8FF Max Hold
    "trace_blue": (59, 130, 246, 255),          # #3B82F6 Min Hold
    "trace_green": (34, 211, 102, 255),         # #22D366 Average
    "trace_amber": (255, 152, 0, 255),          # #FF9800 Reference
    "peak_fill": (255, 61, 0, 255),             # #FF3D00 peak diamond center
    "peak_outline": (255, 179, 0, 255),         # #FFB300 peak diamond outline
    "status_red": (239, 83, 80, 255),           # #EF5350 generator active & errors
    "arinst_blue": (0, 120, 212, 255),          # #0078D4 primary instrument action
    "arinst_blue_hover": (24, 138, 224, 255),   # #188AE0 hover
    "stop_btn_bg": (240, 243, 247, 255),        # #F0F3F7 crisp light Stop button (photo)
    "stop_btn_hover": (255, 255, 255, 255),     # #FFFFFF Stop button hover
    "stop_btn_fg": (20, 24, 30, 255),           # #14181E dark text on Stop button
    # Compatibility aliases for shared status labels
    "bg": (0, 0, 0, 255),
    "fg": (238, 242, 246, 255),
    "fg_muted": (162, 171, 184, 255),
    "accent": (41, 182, 246, 255),
    "danger": (239, 83, 80, 255),
}

# Light left control drawer (1:1 original Arinst SSA-TG-LC aesthetic)
SIDEBAR_LIGHT = {
    "bg": (234, 239, 245, 255),                 # #EAEFF5
    "card": (220, 227, 237, 255),               # #DCE3ED
    "card_border": (195, 205, 217, 255),        # #C3CDD9
    "control": (247, 249, 252, 255),            # #F7F9FC
    "control_hover": (231, 237, 245, 255),      # #E7EDF5
    "control_active": (212, 223, 237, 255),     # #D4DFED
    "control_border": (174, 185, 199, 255),     # #AEB9C7
    "tab": (216, 224, 235, 255),                # #D8E0EB
    "tab_hover": (232, 238, 246, 255),          # #E8EEF6
    "tab_active": (247, 249, 252, 255),         # #F7F9FC
    "text": (24, 32, 42, 255),                  # #18202A
    "text_muted": (71, 84, 103, 255),           # #475467
    "accent": (0, 120, 212, 255),               # #0078D4
    "table_header": (210, 219, 231, 255),       # #D2DBE7
    "scrollbar_bg": (225, 231, 239, 255),       # #E1E7EF
    "scrollbar_grab": (174, 185, 199, 255),     # #AEB9C7
}

# Neutral graphite dark left control drawer (optional toggle)
SIDEBAR_DARK = {
    "bg": (28, 30, 34, 255),                    # #1C1E22
    "card": (36, 39, 44, 255),                  # #24272C
    "card_border": (56, 60, 68, 255),           # #383C44
    "control": (46, 50, 56, 255),               # #2E3238
    "control_hover": (58, 63, 71, 255),         # #3A3F47
    "control_active": (68, 74, 84, 255),        # #444A54
    "control_border": (72, 77, 87, 255),        # #484D57
    "tab": (32, 35, 40, 255),                   # #202328
    "tab_hover": (46, 50, 56, 255),             # #2E3238
    "tab_active": (54, 59, 66, 255),            # #363B42
    "text": (236, 239, 244, 255),               # #ECEFF4
    "text_muted": (160, 168, 180, 255),         # #A0A8B4
    "accent": (41, 182, 246, 255),              # #29B6F6
    "table_header": (42, 46, 52, 255),          # #2A2E34
    "scrollbar_bg": (28, 30, 34, 255),          # #1C1E22
    "scrollbar_grab": (72, 77, 87, 255),        # #484D57
}


def find_cyrillic_font(system_name: str | None = None) -> str | None:
    """Locate a clean system TTF/TTC with Cyrillic support on Windows, macOS, or Linux."""
    sys_name = system_name or platform.system()
    if sys_name == "Windows":
        candidates = [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\consola.ttf",
        ]
    elif sys_name == "Darwin":
        candidates = [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Supplemental/Helvetica.ttc",
            "/System/Library/Fonts/SFNS.ttf",
            "/Library/Fonts/Arial Unicode.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/opentype/noto/NotoSans-Regular.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return path
    return None


def _build_sidebar_theme(pal: dict[str, tuple[int, int, int, int]]) -> int | str:
    """Build a complete Dear PyGui widget theme for the left control drawer."""
    with dpg.theme() as th:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, pal["bg"])
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, pal["bg"])
            dpg.add_theme_color(dpg.mvThemeCol_PopupBg, pal["control"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, pal["control"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered, pal["control_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgActive, pal["control_active"])
            dpg.add_theme_color(dpg.mvThemeCol_Button, pal["control"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, pal["control_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, pal["control_active"])
            dpg.add_theme_color(dpg.mvThemeCol_CheckMark, pal["accent"])
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrab, pal["accent"])
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrabActive, pal["accent"])
            dpg.add_theme_color(dpg.mvThemeCol_Header, pal["control_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, pal["control_active"])
            dpg.add_theme_color(dpg.mvThemeCol_HeaderActive, pal["control_active"])
            dpg.add_theme_color(dpg.mvThemeCol_Tab, pal["tab"])
            dpg.add_theme_color(dpg.mvThemeCol_TabHovered, pal["tab_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_TabActive, pal["tab_active"])
            dpg.add_theme_color(dpg.mvThemeCol_TabUnfocused, pal["tab"])
            dpg.add_theme_color(dpg.mvThemeCol_TabUnfocusedActive, pal["tab_active"])
            dpg.add_theme_color(dpg.mvThemeCol_Border, pal["control_border"])
            dpg.add_theme_color(dpg.mvThemeCol_Separator, pal["card_border"])
            dpg.add_theme_color(dpg.mvThemeCol_Text, pal["text"])
            dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, pal["text_muted"])
            dpg.add_theme_color(dpg.mvThemeCol_TableHeaderBg, pal["table_header"])
            dpg.add_theme_color(dpg.mvThemeCol_TableBorderStrong, pal["card_border"])
            dpg.add_theme_color(dpg.mvThemeCol_TableBorderLight, pal["card_border"])
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarBg, pal["scrollbar_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_ScrollbarGrab, pal["scrollbar_grab"])
            dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1)
            dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 1)
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_GrabRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_TabRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 6, 4)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 6, 5)
    return th


def _build_card_theme(pal: dict[str, tuple[int, int, int, int]]) -> int | str:
    """Build grouped parameter container theme inside the sidebar."""
    with dpg.theme() as th:
        with dpg.theme_component(dpg.mvChildWindow):
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, pal["card"])
            dpg.add_theme_color(dpg.mvThemeCol_Border, pal["card_border"])
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 1)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 8, 6)
    return th


def apply_arinst_theme() -> dict[str, int | str]:
    """Register fonts and Dear PyGui themes for the Arinst benchtop instrument UI."""
    font_path = find_cyrillic_font()
    if font_path:
        with dpg.font_registry():
            default_font = dpg.add_font(font_path, 15)
            dpg.bind_font(default_font)

    with dpg.theme() as global_theme:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, COLORS["header_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, COLORS["header_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_PopupBg, COLORS["header_surface"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, COLORS["header_surface"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered, COLORS["header_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgActive, COLORS["header_border"])
            dpg.add_theme_color(dpg.mvThemeCol_TitleBg, COLORS["header_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_TitleBgActive, COLORS["header_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_Button, COLORS["header_surface"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, COLORS["header_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonActive, COLORS["arinst_blue"])
            dpg.add_theme_color(dpg.mvThemeCol_CheckMark, COLORS["cyan_readout"])
            dpg.add_theme_color(dpg.mvThemeCol_SliderGrab, COLORS["cyan_readout"])
            dpg.add_theme_color(dpg.mvThemeCol_Header, COLORS["header_surface"])
            dpg.add_theme_color(dpg.mvThemeCol_HeaderHovered, COLORS["header_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_Border, COLORS["header_border"])
            dpg.add_theme_color(dpg.mvThemeCol_Text, COLORS["fg_light"])
            dpg.add_theme_color(dpg.mvThemeCol_TextDisabled, COLORS["fg_dim"])
            dpg.add_theme_style(dpg.mvStyleVar_WindowRounding, 0)
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 0)
            dpg.add_theme_style(dpg.mvStyleVar_FrameRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_GrabRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_TabRounding, 2)
            dpg.add_theme_style(dpg.mvStyleVar_WindowBorderSize, 0)
            dpg.add_theme_style(dpg.mvStyleVar_ChildBorderSize, 1)
            dpg.add_theme_style(dpg.mvStyleVar_FrameBorderSize, 1)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 6, 4)
            dpg.add_theme_style(dpg.mvStyleVar_FramePadding, 6, 4)
            dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 6, 5)
    dpg.bind_theme(global_theme)

    with dpg.theme() as canvas_black:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, COLORS["canvas_black"])
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, COLORS["canvas_black"])
            dpg.add_theme_color(dpg.mvThemeCol_Border, (38, 42, 48, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Text, COLORS["fg_light"])
            dpg.add_theme_style(dpg.mvStyleVar_ChildRounding, 0)
            dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 6, 4)

    with dpg.theme() as plot_oscilloscope:
        with dpg.theme_component(dpg.mvPlot):
            dpg.add_theme_color(dpg.mvPlotCol_PlotBg, COLORS["canvas_black"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_FrameBg, COLORS["canvas_black"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_PlotBorder, COLORS["plot_border"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_AxisBg, COLORS["canvas_black"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_AxisGrid, COLORS["plot_grid"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_AxisTick, COLORS["plot_tick"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_AxisText, COLORS["fg_light"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_LegendBg, (14, 16, 20, 220), category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_LegendBorder, COLORS["plot_border"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_LegendText, COLORS["fg_light"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_Crosshairs, (180, 190, 204, 180), category=dpg.mvThemeCat_Plots)
            dpg.add_theme_style(dpg.mvPlotStyleVar_PlotPadding, 8, 6, category=dpg.mvThemeCat_Plots)

    def _make_line_theme(color: tuple[int, int, int, int], weight: float = 1.8):
        with dpg.theme() as th:
            with dpg.theme_component(dpg.mvLineSeries):
                dpg.add_theme_color(dpg.mvPlotCol_Line, color, category=dpg.mvThemeCat_Plots)
                dpg.add_theme_style(dpg.mvPlotStyleVar_LineWeight, weight, category=dpg.mvThemeCat_Plots)
        return th

    with dpg.theme() as theme_peaks:
        with dpg.theme_component(dpg.mvScatterSeries):
            dpg.add_theme_color(dpg.mvPlotCol_MarkerFill, COLORS["peak_fill"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_MarkerOutline, COLORS["peak_outline"], category=dpg.mvThemeCat_Plots)
            dpg.add_theme_style(dpg.mvPlotStyleVar_Marker, dpg.mvPlotMarker_Diamond, category=dpg.mvThemeCat_Plots)
            dpg.add_theme_style(dpg.mvPlotStyleVar_MarkerSize, 5, category=dpg.mvThemeCat_Plots)

    with dpg.theme() as theme_btn_run:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button, COLORS["arinst_blue"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, COLORS["arinst_blue_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Border, (0, 96, 176, 255))

    with dpg.theme() as theme_btn_stop_light:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button, COLORS["stop_btn_bg"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, COLORS["stop_btn_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_Text, COLORS["stop_btn_fg"])
            dpg.add_theme_color(dpg.mvThemeCol_Border, (170, 178, 190, 255))

    with dpg.theme() as theme_btn_action:
        with dpg.theme_component(dpg.mvButton):
            dpg.add_theme_color(dpg.mvThemeCol_Button, COLORS["arinst_blue"])
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, COLORS["arinst_blue_hover"])
            dpg.add_theme_color(dpg.mvThemeCol_Text, (255, 255, 255, 255))

    return {
        "sidebar_light": _build_sidebar_theme(SIDEBAR_LIGHT),
        "sidebar_dark": _build_sidebar_theme(SIDEBAR_DARK),
        "card_light": _build_card_theme(SIDEBAR_LIGHT),
        "card_dark": _build_card_theme(SIDEBAR_DARK),
        "canvas_black": canvas_black,
        "plot_oscilloscope": plot_oscilloscope,
        "live": _make_line_theme(COLORS["trace_yellow"], weight=1.9),
        "max_hold": _make_line_theme(COLORS["trace_cyan"], weight=1.5),
        "min_hold": _make_line_theme(COLORS["trace_blue"], weight=1.5),
        "avg": _make_line_theme(COLORS["trace_green"], weight=1.6),
        "ref": _make_line_theme(COLORS["trace_amber"], weight=1.5),
        "peaks": theme_peaks,
        "btn_run": theme_btn_run,
        "btn_stop_light": theme_btn_stop_light,
        "btn_accent": theme_btn_action,
        "btn_danger": theme_btn_stop_light,
    }


# Alias kept for any external callers/tests
apply_pro_max_theme = apply_arinst_theme
