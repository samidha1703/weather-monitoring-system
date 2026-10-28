"""Reusable weather cards and the expandable activity drawer."""

from datetime import datetime
from pathlib import Path
import tkinter as tk
import customtkinter as ctk
from PIL import Image

from ui.theme import ThemeManager


FONT = "Segoe UI Variable"
ICON_DIR = Path(__file__).resolve().parents[1] / "assets" / "icons"
SEVERITY_COLORS = {
    "info": "#5798D5",
    "success": "#32B89F",
    "warning": "#E7A449",
    "error": "#E06C75",
}


def condition_icon(condition: str, is_day: bool = True) -> str:
    value = (condition or "").casefold()
    if "thunder" in value or "storm" in value:
        return "storm"
    if "rain" in value or "drizzle" in value or "shower" in value:
        return "rain"
    if "snow" in value:
        return "snow"
    if "fog" in value:
        return "fog"
    if "cloud" in value or "overcast" in value:
        return "cloud"
    return "clear_day" if is_day else "night"


class DailyRangeCard(ctk.CTkFrame):
    """Shows today's live temperature range using only returned API values."""

    def __init__(self, master, palette, weather):
        super().__init__(
            master,
            corner_radius=22,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text="Today's temperature",
            font=(FONT, 18, "bold"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=22, pady=(17, 1))
        ctk.CTkLabel(
            self,
            text="CURRENT",
            font=(FONT, 10, "bold"),
            text_color=palette.muted,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", padx=23)

        current = weather.get("temperature")
        current_text = f"{current:.0f}°" if isinstance(current, (int, float)) else "—°"
        ctk.CTkLabel(
            self,
            text=current_text,
            font=(FONT, 42, "normal"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=2, column=0, sticky="w", padx=19, pady=(0, 3))

        low = weather.get("min_temp")
        high = weather.get("max_temp")
        valid_range = (
            isinstance(low, (int, float))
            and isinstance(high, (int, float))
            and high >= low
        )
        track = ctk.CTkFrame(
            self,
            height=8,
            corner_radius=8,
            fg_color=palette.border,
        )
        track.grid(row=3, column=0, sticky="ew", padx=24, pady=(8, 0))
        track.grid_propagate(False)
        if valid_range:
            ctk.CTkFrame(
                track,
                height=8,
                corner_radius=8,
                fg_color=palette.accent,
            ).place(relx=0, rely=0, relwidth=1, relheight=1)
            if isinstance(current, (int, float)):
                span = max(high - low, 1)
                position = max(0.0, min(1.0, (current - low) / span))
                ctk.CTkFrame(
                    track,
                    width=14,
                    height=14,
                    corner_radius=7,
                    fg_color=palette.text,
                    border_width=2,
                    border_color=palette.surface,
                ).place(relx=position, rely=0.5, anchor="center")

        range_labels = ctk.CTkFrame(self, fg_color="transparent")
        range_labels.grid(row=4, column=0, sticky="ew", padx=23, pady=(9, 15))
        range_labels.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(
            range_labels,
            text=f"Low  {self._temperature(low)}°",
            font=(FONT, 11),
            text_color=palette.muted,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            range_labels,
            text=f"High  {self._temperature(high)}°",
            font=(FONT, 11, "bold"),
            text_color=palette.text,
            anchor="e",
        ).grid(row=0, column=1, sticky="e")

    @staticmethod
    def _temperature(value):
        return "—" if value is None else f"{value:.0f}"


class TodayCard(ctk.CTkFrame):
    """Compact sunrise and wind summary with a link to the forecast view."""

    def __init__(self, master, palette, weather, on_forecast):
        super().__init__(
            master,
            corner_radius=22,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text="Current conditions",
            font=(FONT, 18, "bold"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=19, pady=(16, 8))

        uv_index = weather.get("uv_index")
        wind = weather.get("wind_speed")
        chance = weather.get("rain_probability")
        humidity = weather.get("humidity")
        sunset = self._time(weather.get("sunset"))
        self._detail_row(
            1,
            palette,
            "weather_clear_day",
            "UV index",
            "—" if uv_index is None else f"{uv_index:g}",
            f"Rain chance {chance}%" if chance is not None else "Rain chance unavailable",
        )
        self._detail_row(
            2,
            palette,
            "trend",
            "Wind",
            "—" if wind is None else f"{wind:g} km/h",
            (
                f"Humidity {humidity}% · Sunset {sunset}"
                if humidity is not None and sunset != "—"
                else f"Humidity {humidity}%" if humidity is not None else "Humidity unavailable"
            ),
        )
        ctk.CTkButton(
            self,
            text="See the 7-day forecast   →",
            command=on_forecast,
            height=44,
            corner_radius=12,
            fg_color=palette.accent,
            hover_color=palette.accent_hover,
            text_color=palette.accent_text,
            font=(FONT, 12, "bold"),
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", padx=17, pady=(8, 13))

    def _detail_row(self, row, palette, icon, title, value, note):
        detail = ctk.CTkFrame(
            self,
            corner_radius=13,
            fg_color=palette.elevated,
        )
        detail.grid(row=row, column=0, sticky="ew", padx=15, pady=4)
        detail.grid_columnconfigure(2, weight=1)
        image = None
        path = ICON_DIR / f"{icon}.png"
        if path.is_file():
            source = Image.open(path).convert("RGBA")
            image = ctk.CTkImage(
                light_image=source,
                dark_image=source,
                size=(20, 20),
            )
            if not hasattr(self, "_detail_images"):
                self._detail_images = []
            self._detail_images.append(image)
        ctk.CTkLabel(detail, text="", image=image).grid(
            row=0, column=0, rowspan=2, padx=(12, 8), pady=8
        )
        ctk.CTkLabel(
            detail,
            text=title,
            font=(FONT, 11),
            text_color=palette.muted,
            anchor="w",
        ).grid(row=0, column=1, sticky="w", pady=(8, 0))
        ctk.CTkLabel(
            detail,
            text=value,
            font=(FONT, 12, "bold"),
            text_color=palette.text,
            anchor="e",
        ).grid(row=0, column=2, sticky="e", padx=(8, 12), pady=(8, 0))
        ctk.CTkLabel(
            detail,
            text=note,
            font=(FONT, 10),
            text_color=palette.muted,
            anchor="w",
        ).grid(row=1, column=1, columnspan=2, sticky="ew", pady=(0, 8))

    @staticmethod
    def _time(value):
        if not value:
            return "—"
        try:
            return datetime.fromisoformat(value).strftime("%I:%M %p").lstrip("0")
        except (TypeError, ValueError):
            return str(value)


class HeroCard(ctk.CTkFrame):
    def __init__(self, master, palette, theme_manager: ThemeManager):
        super().__init__(
            master,
            corner_radius=26,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        self.palette = palette
        self.theme_manager = theme_manager
        self.weather = None
        self.gradient = theme_manager.gradient_for("clear", True)
        self._art_offset = 0
        self._art_direction = 1
        self._weather_images = {}
        for icon_name in (
            "clear_day",
            "night",
            "cloud",
            "rain",
            "storm",
            "snow",
            "fog",
        ):
            icon_path = ICON_DIR / f"weather_{icon_name}.png"
            if icon_path.is_file():
                image = tk.PhotoImage(file=str(icon_path))
                self._weather_images[icon_name] = image.zoom(2, 2)
        self.canvas = tk.Canvas(
            self,
            height=310,
            bg=self.gradient[0],
            highlightthickness=0,
            bd=0,
        )
        self.canvas.pack(fill="both", expand=True, padx=1, pady=1)
        self.canvas.bind("<Configure>", self._draw_hero)
        self.canvas.bind("<Motion>", self._hover)
        self.after(900, self._animate_art)

    def update_weather(self, weather: dict):
        self.weather = weather
        observed = weather.get("date_time", "")
        try:
            time_value = datetime.fromisoformat(observed).hour
        except (TypeError, ValueError):
            time_value = datetime.now().hour
        is_day = bool(weather.get("is_day", 1))
        target = self.theme_manager.gradient_for(
            weather.get("condition", ""), is_day, time_value
        )
        old = self.gradient
        self.theme_manager.animate_gradient(
            self.canvas, old, target, self._apply_gradient
        )
        self.gradient = target
        self._draw_hero()

    def _apply_gradient(self, colors):
        self.gradient = colors
        self._draw_hero()

    def _draw_hero(self, event=None):
        if not self.winfo_exists():
            return
        if event is not None:
            self.canvas.configure(bg=self.gradient[0])
        width = max(self.canvas.winfo_width(), 600)
        height = max(self.canvas.winfo_height(), 280)
        self.canvas.delete("all")
        for y in range(height):
            ratio = y / max(height - 1, 1)
            color = ThemeManager.blend(self.gradient[0], self.gradient[1], ratio)
            self.canvas.create_line(0, y, width, y, fill=color)

        weather = self.weather or {}
        city = weather.get("city", "Search a city to begin")
        condition = weather.get("condition", "Your local forecast, beautifully clear")
        is_day = bool(weather.get("is_day", 1))
        ink = ThemeManager.contrast_text(self.gradient[0])
        secondary_ink = ThemeManager.blend(ink, self.gradient[0], 0.28)
        icon = condition_icon(condition, is_day)
        icon_x, icon_y = width - 190, 130
        if icon in {"clear_day", "night"}:
            halo = "#FFD878" if is_day else "#D8DDFB"
            self.canvas.create_oval(
                icon_x - 74,
                icon_y - 74,
                icon_x + 74,
                icon_y + 74,
                fill=halo,
                outline="",
                stipple="gray50",
                tags=("weather_halo",),
            )
        self.canvas.create_text(
            32, 38,
            text="CURRENT CONDITIONS",
            anchor="w",
            fill=secondary_ink,
            font=(FONT, 9, "bold"),
        )
        self.canvas.create_text(
            30, 78,
            text=city,
            anchor="w",
            fill=ink,
            font=(FONT, 26, "bold"),
        )
        if weather:
            temperature = weather.get("temperature")
            temperature_text = (
                f"{temperature:.0f}°"
                if isinstance(temperature, (int, float))
                else "—"
            )
            icon = condition_icon(condition, is_day)
            self._draw_weather_icon(icon_x, icon_y, icon, is_day)
            self.canvas.create_text(
                34, 160,
                text=temperature_text,
                anchor="w",
                fill=ink,
                font=(FONT, 82, "normal"),
            )
            self.canvas.create_text(
                45, 217,
                text=condition,
                anchor="w",
                fill=secondary_ink,
                font=(FONT, 15),
            )
            observed = weather.get("date_time", "")
            try:
                date_text = datetime.fromisoformat(observed).strftime("%A, %d %B · %H:%M")
            except (TypeError, ValueError):
                date_text = observed or "Latest observation"
            self.canvas.create_text(
                34, 252,
                text=date_text,
                anchor="w",
                fill=secondary_ink,
                font=(FONT, 10),
            )
            self._draw_metrics(width, weather)
        else:
            self._draw_weather_icon(icon_x, icon_y, "clear_day", True)
            self.canvas.create_text(
                34, 158,
                text="—°",
                anchor="w",
                fill=ink,
                font=(FONT, 82, "normal"),
            )
            self.canvas.create_text(
                45, 217,
                text=condition,
                anchor="w",
                fill=secondary_ink,
                font=(FONT, 15),
            )
            self.canvas.create_text(
                34, 252,
                text="Enter one or more cities to see the weather",
                anchor="w",
                fill=secondary_ink,
                font=(FONT, 10),
            )

    def _draw_weather_icon(self, x, y, kind, is_day):
        canvas = self.canvas
        image = self._weather_images.get(kind)
        if image is not None:
            canvas.create_image(
                x, y, image=image, anchor="center", tags=("weather_art",)
            )
            return
        if kind == "clear_day" or kind == "night":
            sun_color = "#FFD878" if is_day else "#F1F1D2"
            canvas.create_oval(
                x - 39, y - 39, x + 39, y + 39,
                fill=sun_color, outline="", tags=("weather_art",),
            )
            if not is_day:
                canvas.create_oval(
                    x - 13, y - 46, x + 45, y + 12,
                    fill=self.gradient[0], outline="", tags=("weather_art",),
                )
        else:
            cloud = "#EDF5F7"
            canvas.create_oval(
                x - 54, y - 12, x - 5, y + 34,
                fill=cloud, outline="", tags=("weather_art",),
            )
            canvas.create_oval(
                x - 22, y - 32, x + 28, y + 28,
                fill=cloud, outline="", tags=("weather_art",),
            )
            canvas.create_oval(
                x + 10, y - 10, x + 55, y + 32,
                fill=cloud, outline="", tags=("weather_art",),
            )
            canvas.create_rectangle(
                x - 29, y + 3, x + 34, y + 32,
                fill=cloud, outline="", tags=("weather_art",),
            )
            if kind in {"rain", "storm"}:
                for offset in (-26, 0, 27):
                    canvas.create_line(
                        x + offset, y + 36, x + offset - 7, y + 52,
                        fill="#73BFCB", width=4, capstyle=tk.ROUND,
                        tags=("weather_art",),
                    )
            if kind == "storm":
                canvas.create_line(
                    x + 9, y + 30, x - 2, y + 49,
                    x + 8, y + 49, x - 4, y + 68,
                    fill="#ECA54A", width=4, capstyle=tk.ROUND,
                    tags=("weather_art",),
                )

    def _draw_metrics(self, width, weather):
        metrics = (
            ("FEELS LIKE", weather.get("feels_like"), "°"),
            ("HIGH", weather.get("max_temp"), "°"),
            ("LOW", weather.get("min_temp"), "°"),
            ("HUMIDITY", weather.get("humidity"), "%"),
            ("WIND", weather.get("wind_speed"), " km/h"),
        )
        left = max(width - 392, 330)
        top = 252
        spacing = 72
        for index, (label, value, suffix) in enumerate(metrics):
            x = left + index * spacing
            if x > width - 20:
                break
            value_text = "—" if value is None else f"{value}{suffix}"
            self.canvas.create_text(
                x, top,
                text=label,
                anchor="w",
                fill=ThemeManager.blend(
                    ThemeManager.contrast_text(self.gradient[0]),
                    self.gradient[0],
                    0.28,
                ),
                font=(FONT, 9, "bold"),
            )
            self.canvas.create_text(
                x, top + 23,
                text=value_text,
                anchor="w",
                fill=ThemeManager.contrast_text(self.gradient[0]),
                font=(FONT, 12, "bold"),
            )

    def _hover(self, event):
        if event.x > self.canvas.winfo_width() - 230:
            self.canvas.configure(cursor="hand2")
        else:
            self.canvas.configure(cursor="")

    def _animate_art(self):
        if not self.winfo_exists():
            return
        if self.canvas.find_withtag("weather_art"):
            delta = self._art_direction * 0.6
            self._art_offset += delta
            self.canvas.move("weather_art", 0, delta)
            if self._art_offset >= 3.6:
                self._art_direction = -1
            elif self._art_offset <= -3.6:
                self._art_direction = 1
        self.after(95, self._animate_art)

    def set_palette(self, palette):
        self.palette = palette
        self.configure(fg_color=palette.surface, border_color=palette.border)
        self._draw_hero()


class CityCard(ctk.CTkFrame):
    def __init__(self, master, weather, palette):
        super().__init__(
            master,
            corner_radius=20,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        self.palette = palette
        self.weather = weather
        self.grid_columnconfigure(0, weight=1)
        self._build()

    def _build(self):
        weather = self.weather
        temp = weather.get("temperature")
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 2))
        ctk.CTkLabel(
            head,
            text=weather.get("city", "Unknown").title(),
            font=(FONT, 15, "bold"),
            text_color=self.palette.text,
        ).pack(side="left")
        condition = weather.get("condition") or "Conditions unavailable"
        ctk.CTkLabel(
            self,
            text=condition,
            font=(FONT, 11),
            text_color=self.palette.muted,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16)
        ctk.CTkLabel(
            self,
            text=f"{temp:.0f}°" if isinstance(temp, (int, float)) else "—°",
            font=(FONT, 45, "normal"),
            text_color=self.palette.text,
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 3))

        metrics = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color=self.palette.elevated,
        )
        metrics.grid(row=3, column=0, sticky="ew", padx=12, pady=(2, 13))
        metrics.grid_columnconfigure((0, 1), weight=1)
        values = (
            ("HUMIDITY", weather.get("humidity"), "%"),
            ("WIND", weather.get("wind_speed"), " km/h"),
        )
        for column, (label, value, suffix) in enumerate(values):
            cell = ctk.CTkFrame(metrics, fg_color="transparent")
            cell.grid(row=0, column=column, sticky="ew", padx=9, pady=8)
            ctk.CTkLabel(
                cell,
                text=label,
                font=(FONT, 9, "bold"),
                text_color=self.palette.muted,
                anchor="w",
            ).pack(fill="x")
            ctk.CTkLabel(
                cell,
                text="—" if value is None else f"{value}{suffix}",
                font=(FONT, 12, "bold"),
                text_color=self.palette.text,
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

class ActivityDrawer(ctk.CTkFrame):
    """Compact timestamped log with severity colour and collapse support."""

    def __init__(self, master, palette, height=150):
        super().__init__(
            master,
            corner_radius=17,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        self.palette = palette
        self.expanded = False
        self.pack_propagate(False)
        self.configure(height=0)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(9, 4))
        ctk.CTkLabel(
            top,
            text="ACTIVITY",
            font=(FONT, 10, "bold"),
            text_color=palette.muted,
        ).pack(side="left")
        self.count_label = ctk.CTkLabel(
            top,
            text="0 events",
            font=(FONT, 10),
            text_color=palette.muted,
        )
        self.count_label.pack(side="right")
        self.log = ctk.CTkTextbox(
            self,
            height=100,
            corner_radius=11,
            border_width=0,
            fg_color=palette.elevated,
            text_color=palette.text,
            font=(FONT, 10),
            wrap="word",
        )
        self.log.pack(fill="both", expand=True, padx=10, pady=(2, 10))
        self.log.configure(state="disabled")
        self.height = height
        self.event_count = 0

    def toggle(self):
        self.expanded = not self.expanded
        self.configure(height=self.height if self.expanded else 0)
        if self.expanded:
            self.pack_propagate(False)
        return self.expanded

    def add(self, message: str, severity: str = "info"):
        stamp = datetime.now().strftime("%H:%M:%S")
        color = SEVERITY_COLORS.get(severity, SEVERITY_COLORS["info"])
        self.log.configure(state="normal")
        tag = f"severity_{severity}"
        self.log.tag_config(tag, foreground=color)
        self.log.insert("end", f"●  {stamp}   ", tag)
        self.log.insert("end", f"{message}\n")
        self.log.see("end")
        self.log.configure(state="disabled")
        self.event_count += 1
        self.count_label.configure(text=f"{self.event_count} events")

    def set_palette(self, palette):
        self.palette = palette
        self.configure(fg_color=palette.surface, border_color=palette.border)
        self.log.configure(
            fg_color=palette.elevated,
            text_color=palette.text,
        )
