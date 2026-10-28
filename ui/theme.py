"""Appearance palettes and weather-aware hero colour transitions."""

from __future__ import annotations

from dataclasses import dataclass
import customtkinter as ctk


@dataclass(frozen=True)
class Palette:
    background: str
    surface: str
    elevated: str
    sidebar: str
    text: str
    muted: str
    border: str
    accent: str
    accent_hover: str
    accent_text: str
    input: str
    soft: str
    chart_grid: str
    chart_accent: str
    status: str
    place_colors: tuple[str, str, str]
    control_text: str


PALETTES = {
    "light": Palette(
        background="#F1F6FC",
        surface="#FFFFFF",
        elevated="#EAF2FC",
        sidebar="#FFFFFF",
        text="#233B59",
        muted="#667F9D",
        border="#D8E5F4",
        accent="#3478D4",
        accent_hover="#2868BF",
        accent_text="#FFFFFF",
        input="#F7FAFE",
        soft="#E5EFFD",
        chart_grid="#E1EAF5",
        chart_accent="#3478D4",
        status="#3478D4",
        place_colors=("#3478D4", "#62A2E8", "#82B7ED"),
        control_text="#000000",
    ),
    "dark": Palette(
        background="#101722",
        surface="#192332",
        elevated="#202D3E",
        sidebar="#111B29",
        text="#EAF1FA",
        muted="#9AA9BC",
        border="#2D3B4D",
        accent="#43C6B7",
        accent_hover="#35AE9F",
        accent_text="#10212C",
        input="#202C3A",
        soft="#233B46",
        chart_grid="#344253",
        chart_accent="#49BDB0",
        status="#32B89F",
        place_colors=("#65B89E", "#F2BC5B", "#68A8D9"),
        control_text="#EAF1FA",
    ),
}

WEATHER_GRADIENTS = {
    "clear_day": ("#3685DE", "#64BFE1"),
    "night": ("#24264F", "#11182E"),
    "cloudy": ("#66839E", "#A9C6D9"),
    "rain": ("#256D91", "#58AFC3"),
    "storm": ("#464C72", "#8A83B0"),
    "sunrise": ("#E98D72", "#877CC5"),
}


def _rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb)


class ThemeManager:
    """Owns the app palette and smoothly updates the weather hero."""

    def __init__(self, mode: str = "light"):
        self.mode = mode
        self.palette = PALETTES[mode]

    def toggle(self) -> str:
        self.mode = "dark" if self.mode == "light" else "light"
        self.palette = PALETTES[self.mode]
        ctk.set_appearance_mode(self.mode)
        return self.mode

    def set_mode(self, mode: str) -> None:
        if mode not in PALETTES:
            raise ValueError(f"Unknown appearance mode: {mode}")
        self.mode = mode
        self.palette = PALETTES[mode]
        ctk.set_appearance_mode(mode)

    @staticmethod
    def gradient_for(condition: str, is_day: bool, hour: int | None = None):
        condition = (condition or "").casefold()
        if not is_day:
            return WEATHER_GRADIENTS["night"]
        if hour is not None and (5 <= hour <= 7 or 17 <= hour <= 19):
            return WEATHER_GRADIENTS["sunrise"]
        if any(word in condition for word in ("thunder", "storm")):
            return WEATHER_GRADIENTS["storm"]
        if any(word in condition for word in ("rain", "drizzle", "shower")):
            return WEATHER_GRADIENTS["rain"]
        if any(word in condition for word in ("cloud", "fog", "overcast")):
            return WEATHER_GRADIENTS["cloudy"]
        return WEATHER_GRADIENTS["clear_day"]

    @staticmethod
    def blend(start: str, end: str, fraction: float) -> str:
        first, second = _rgb(start), _rgb(end)
        return _hex(
            tuple(
                round(a + (b - a) * fraction)
                for a, b in zip(first, second)
            )
        )

    @staticmethod
    def contrast_text(background: str) -> str:
        red, green, blue = _rgb(background)
        luminance = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
        return "#334650" if luminance > 0.58 else "#F6F7F8"

    def animate_gradient(self, widget, old, new, draw, steps: int = 16):
        """Fade through a sequence of gradient pairs using Tk's event loop."""
        for step in range(steps + 1):
            amount = step / steps
            pair = tuple(
                self.blend(old[index], new[index], amount)
                for index in range(2)
            )
            widget.after(step * 14, lambda pair=pair: draw(pair))
