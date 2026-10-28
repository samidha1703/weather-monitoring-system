"""Lightweight left navigation rail and saved-place list."""

from pathlib import Path
import customtkinter as ctk
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
ICON_DIR = ROOT / "assets" / "icons"
FONT = "Segoe UI Variable"
NAVIGATION = (
    ("dashboard", "Overview", "home"),
    ("history", "History", "history"),
    ("forecast", "Forecast", "forecast"),
    ("compare", "Compare", "compare"),
    ("trend", "Temp trend", "trend"),
)


def icon_image(name: str, size: int = 20):
    path = ICON_DIR / f"{name}.png"
    if not path.is_file():
        return None
    image = Image.open(path).convert("RGBA")
    return ctk.CTkImage(light_image=image, dark_image=image, size=(size, size))


class Sidebar(ctk.CTkFrame):
    """Sidebar for navigation and saved cities; app actions live in the header."""

    def __init__(
        self,
        master,
        palette,
        saved_city_var,
        saved_cities,
        on_navigate,
        on_toggle_theme,
        on_toggle_activity,
    ):
        super().__init__(
            master,
            width=230,
            corner_radius=0,
            fg_color=palette.surface,
        )
        self.grid_propagate(False)
        self.palette = palette
        self.saved_city_var = saved_city_var
        self.on_navigate = on_navigate
        self.on_toggle_theme = on_toggle_theme
        self.on_toggle_activity = on_toggle_activity
        self.nav_buttons = {}
        self.place_buttons = {}
        self._active = "dashboard"
        self._build(saved_cities)

    def _build(self, saved_cities):
        logo = ctk.CTkFrame(self, fg_color="transparent")
        logo.pack(fill="x", padx=19, pady=(22, 30))
        mark = ctk.CTkFrame(
            logo,
            width=31,
            height=31,
            corner_radius=16,
            fg_color="#377FD5",
        )
        mark.pack(side="left", padx=(0, 8))
        mark.pack_propagate(False)
        ctk.CTkLabel(
            mark,
            text="✳",
            font=(FONT, 19, "bold"),
            text_color="#FFFFFF",
        ).pack(expand=True)
        ctk.CTkLabel(
            logo,
            text="AERIS",
            font=(FONT, 20, "bold"),
            text_color=self.palette.text,
        ).pack(side="left")

        ctk.CTkLabel(
            self,
            text="WORKSPACE",
            font=(FONT, 13, "bold"),
            text_color=self.palette.muted,
            anchor="w",
        ).pack(fill="x", padx=21, pady=(0, 8))
        for key, label, icon_name in NAVIGATION:
            button = ctk.CTkButton(
                self,
                text=f"  {label}",
                image=icon_image(icon_name, 20),
                compound="left",
                command=lambda key=key: self.on_navigate(key),
                anchor="w",
                height=50,
                corner_radius=11,
                fg_color="transparent",
                hover_color=self.palette.soft,
                text_color=self.palette.muted,
                font=(FONT, 16, "bold"),
            )
            button.pack(fill="x", padx=11, pady=2)
            self.nav_buttons[key] = button

        ctk.CTkLabel(
            self,
            text="SAVED PLACES",
            font=(FONT, 13, "bold"),
            text_color=self.palette.muted,
            anchor="w",
        ).pack(fill="x", padx=21, pady=(24, 8))
        self.place_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=self.palette.border,
            scrollbar_button_hover_color=self.palette.muted,
        )
        self.place_frame.pack(fill="both", expand=True, padx=7)
        self.set_cities(saved_cities)
        self.set_active("dashboard")

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=10, pady=15)
        ctk.CTkButton(
            bottom,
            text="  Change mode",
            image=icon_image("theme", 19),
            compound="left",
            command=self.on_toggle_theme,
            anchor="w",
            height=48,
            corner_radius=10,
            fg_color="transparent",
            hover_color=self.palette.soft,
            text_color=self.palette.muted,
            font=(FONT, 15, "bold"),
        ).pack(fill="x", pady=2)
        ctk.CTkButton(
            bottom,
            text="  Activity log",
            image=icon_image("activity", 19),
            compound="left",
            command=self.on_toggle_activity,
            anchor="w",
            height=48,
            corner_radius=10,
            fg_color="transparent",
            hover_color=self.palette.soft,
            text_color=self.palette.muted,
            font=(FONT, 15, "bold"),
        ).pack(fill="x", pady=2)

    def set_active(self, key):
        self._active = key
        for name, button in self.nav_buttons.items():
            active = name == key
            button.configure(
                fg_color=self.palette.soft if active else "transparent",
                text_color=self.palette.accent if active else self.palette.muted,
                font=(FONT, 16, "bold"),
            )

    def set_cities(self, cities):
        for button in self.place_frame.winfo_children():
            button.destroy()
        self.place_buttons.clear()
        if not cities:
            ctk.CTkLabel(
                self.place_frame,
                text="No saved places yet",
                font=(FONT, 13, "bold"),
                text_color=self.palette.muted,
                anchor="w",
            ).pack(fill="x", padx=8, pady=5)
            return

        for index, city in enumerate(cities):
            color = self.palette.place_colors[index % len(self.palette.place_colors)]
            row = ctk.CTkFrame(self.place_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(
                row,
                text="●",
                font=(FONT, 9),
                text_color=color,
            ).pack(side="left", padx=(5, 6))
            button = ctk.CTkButton(
                row,
                text=city,
                command=lambda city=city: self._saved_city_selected(city),
                anchor="w",
                height=42,
                corner_radius=7,
                fg_color="transparent",
                hover_color=self.palette.soft,
                text_color=self.palette.muted,
                font=(FONT, 14, "bold"),
            )
            button.pack(side="left", fill="x", expand=True)
            self.place_buttons[city] = button

    def _saved_city_selected(self, city):
        self.saved_city_var.set(city)
        self.on_navigate("history", city)
