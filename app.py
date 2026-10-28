"""Premium CustomTkinter dashboard for the weather monitoring project."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import queue
import sqlite3
import threading
from pathlib import Path
import tkinter as tk

import customtkinter as ctk
import requests

import weather_api
import weather_basic
import weather_threading
from ui.cards import (
    ActivityDrawer,
    DailyRangeCard,
    HeroCard,
    TodayCard,
)
from ui.sidebar import Sidebar, icon_image
from ui.theme import ThemeManager
from ui.views import (
    CompareView,
    EmptyView,
    ErrorView,
    ForecastView,
    HistoryView,
    TrendView,
)


DB_PATH = Path(__file__).resolve().parent / weather_basic.DB_FILE
FONT = "Segoe UI Variable"
WINDOW_TITLE = "Smart Weather Monitoring and Analysis System"


class WeatherApp:
    """Coordinates the existing data functions and the new visual components."""

    def __init__(self, root=None):
        self.root = root or ctk.CTk()
        self.root.title(WINDOW_TITLE)
        self.root.geometry("1280x820")
        self.root.minsize(1000, 720)
        self.theme = ThemeManager()

        self.city_var = tk.StringVar(master=self.root)
        self.history_city_var = tk.StringVar(master=self.root)
        self.status_var = tk.StringVar(master=self.root, value="Ready")
        self._worker_queue = queue.Queue()
        self._success_handler = None
        self._busy = False
        self._active_view = "dashboard"
        self._current_weather = []
        self._current_forecasts = []
        self._saved_cities = []
        self._activity_entries = []
        self._selected_history = []
        self._compare_rows = []
        self._trend_rows = []
        self._drawer_open = False
        self._notice = None

        ctk.set_appearance_mode(self.theme.mode)
        self._build_shell()
        self._refresh_city_choices()
        self._log("Dashboard ready · searching live weather uses Open-Meteo.", "info")

    def _build_shell(self):
        palette = self.theme.palette
        self.root.configure(fg_color=palette.background)
        self.shell = ctk.CTkFrame(
            self.root,
            corner_radius=0,
            fg_color=palette.background,
        )
        self.shell.pack(fill="both", expand=True)
        self.shell.grid_columnconfigure(1, weight=1)
        self.shell.grid_rowconfigure(0, weight=1)

        self.sidebar = Sidebar(
            self.shell,
            palette,
            self.history_city_var,
            self._saved_cities,
            on_navigate=self.navigate,
            on_toggle_theme=self.toggle_theme,
            on_toggle_activity=self.toggle_activity,
        )
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.main = ctk.CTkFrame(
            self.shell,
            corner_radius=0,
            fg_color=palette.background,
        )
        self.main.grid(row=0, column=1, sticky="nsew", padx=(24, 28), pady=(9, 0))
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(1, weight=1)

        self._build_toolbar()

        self.page_host = ctk.CTkFrame(self.main, fg_color="transparent")
        self.page_host.grid(row=1, column=0, sticky="nsew")
        self.page_host.grid_columnconfigure(0, weight=1)
        self.page_host.grid_rowconfigure(0, weight=1)
        self._render_current_page()

        self.activity = ActivityDrawer(self.main, palette)
        self.activity.grid(row=2, column=0, sticky="ew", pady=(8, 0))
        self.activity.grid_remove()
        for message, severity in self._activity_entries[-100:]:
            self.activity.add(message, severity)

        footer = ctk.CTkFrame(self.main, fg_color="transparent", height=26)
        footer.grid(row=3, column=0, sticky="ew", pady=(7, 9))
        footer.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            footer,
            text="●",
            text_color=palette.status,
            font=(FONT, 11),
        ).grid(row=0, column=0, padx=(4, 6))
        ctk.CTkLabel(
            footer,
            textvariable=self.status_var,
            font=(FONT, 11),
            text_color=palette.muted,
            anchor="w",
        ).grid(row=0, column=1, sticky="w")

    def _build_toolbar(self):
        palette = self.theme.palette
        toolbar = ctk.CTkFrame(self.main, fg_color="transparent", height=116)
        toolbar.grid(row=0, column=0, sticky="ew", pady=(2, 8))
        toolbar.grid_propagate(False)
        toolbar.grid_columnconfigure(0, weight=1)

        greeting = ctk.CTkFrame(toolbar, fg_color="transparent")
        greeting.grid(row=0, column=0, sticky="w")
        now = datetime.now()
        ctk.CTkLabel(
            greeting,
            text=now.strftime("%A, %B %d, %Y").upper(),
            font=(FONT, 10),
            text_color=palette.muted,
            anchor="w",
        ).pack(anchor="w", pady=(2, 0))
        hour = now.hour
        salutation = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
        ctk.CTkLabel(
            greeting,
            text=f"{salutation}, weather watcher",
            font=(FONT, 22, "bold"),
            text_color=palette.text,
            anchor="w",
        ).pack(anchor="w", pady=(1, 0))

        actions = ctk.CTkFrame(toolbar, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e", padx=(12, 0))

        self.search_group = ctk.CTkFrame(actions, fg_color="transparent")
        self.search_group.pack(side="left", padx=(0, 8))

        search_wrap = ctk.CTkFrame(
            self.search_group,
            height=40,
            width=230,
            corner_radius=12,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        search_wrap.pack()
        search_wrap.pack_propagate(False)
        ctk.CTkLabel(
            search_wrap,
            text="",
            image=icon_image("search", 18),
        ).pack(side="left", padx=(11, 5))
        self.city_entry = ctk.CTkEntry(
            search_wrap,
            textvariable=self.city_var,
            border_width=0,
            fg_color="transparent",
            text_color=palette.control_text,
            placeholder_text_color=palette.control_text,
            font=(FONT, 15, "bold"),
            height=38,
        )
        self.city_entry.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.city_entry.bind("<Return>", self._submit_city_search)
        self.city_placeholder = ctk.CTkLabel(
            search_wrap,
            text="Search city",
            font=(FONT, 15, "bold"),
            text_color=palette.control_text,
            fg_color="transparent",
            anchor="w",
        )
        self.city_placeholder.place(x=41, rely=0.5, anchor="w")
        self.city_placeholder.bind(
            "<Button-1>",
            lambda event: event.widget.after(10, self.city_entry.focus_set),
        )
        self.city_var.trace_add("write", self._update_search_placeholder)
        self._update_search_placeholder()

        self.search_notice = ctk.CTkFrame(
            self.search_group,
            width=230,
            height=32,
            corner_radius=10,
            fg_color="#111111",
            border_width=0,
        )
        self.search_notice.place(x=0, y=46)
        self.search_notice.place_forget()
        self.search_notice_label = ctk.CTkLabel(
            self.search_notice,
            text="",
            font=(FONT, 11, "bold"),
            text_color="white",
            anchor="w",
            justify="left",
        )
        self.search_notice_label.pack(fill="both", expand=True, padx=10, pady=7)

        self.refresh_button = ctk.CTkButton(
            actions,
            text="Refresh",
            image=icon_image("refresh_accent", 16),
            command=self.fetch_live_weather,
            width=110,
            height=44,
            corner_radius=11,
            fg_color=palette.surface,
            hover_color=palette.soft,
            border_width=1,
            border_color=palette.border,
            text_color=palette.control_text,
            font=(FONT, 14, "bold"),
            compound="left",
        )
        self.refresh_button.pack(side="left", padx=3)
        self.theme_button = ctk.CTkButton(
            actions,
            text="Change mode",
            image=icon_image("theme_accent", 16),
            command=self.toggle_theme,
            width=150,
            height=44,
            corner_radius=11,
            fg_color=palette.surface,
            hover_color=palette.soft,
            border_width=1,
            border_color=palette.border,
            text_color=palette.control_text,
            font=(FONT, 14, "bold"),
            compound="left",
        )
        self.theme_button.pack(side="left", padx=3)

        controls = ctk.CTkFrame(toolbar, fg_color="transparent")
        controls.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        controls.grid_columnconfigure(0, weight=1)
        self.fetch_button = ctk.CTkButton(
            controls,
            text="Fetch live weather",
            image=icon_image("fetch", 20),
            compound="left",
            command=self.fetch_live_weather,
            width=260,
            height=50,
            corner_radius=15,
            fg_color=palette.accent,
            hover_color=palette.accent_hover,
            text_color=palette.accent_text,
            font=(FONT, 16, "bold"),
        )
        self.fetch_button.grid(row=0, column=0, sticky="e")

    def _submit_city_search(self, event):
        if event.type == tk.EventType.KeyPress:
            self.fetch_live_weather()
        return "break"

    def _update_search_placeholder(self, *_):
        if self.city_var.get():
            self.city_placeholder.place_forget()
        else:
            self.city_placeholder.place(x=41, rely=0.5, anchor="w")

    def _render_current_page(self):
        for child in self.page_host.winfo_children():
            child.destroy()
        if self._active_view == "dashboard":
            self._render_dashboard()
        elif self._active_view == "history":
            city = self.history_city_var.get().strip()
            self._render_component(HistoryView, city, self._selected_history)
        elif self._active_view == "forecast":
            self._render_forecasts()
        elif self._active_view == "compare":
            self._render_component(CompareView, self._compare_rows)
        elif self._active_view == "trend":
            city = self.history_city_var.get().strip()
            self._render_component(TrendView, city, self._trend_rows)
        self.sidebar.set_active(self._active_view)

    def _render_component(self, component, *args):
        view = component(self.page_host, self.theme.palette, *args)
        view.grid(row=0, column=0, sticky="nsew")

    def _render_dashboard(self):
        palette = self.theme.palette
        dashboard = ctk.CTkScrollableFrame(
            self.page_host,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=palette.border,
            scrollbar_button_hover_color=palette.muted,
        )
        dashboard.grid(row=0, column=0, sticky="nsew")
        dashboard.grid_columnconfigure(0, weight=3)
        dashboard.grid_columnconfigure(1, weight=2)

        if not self._current_weather:
            empty = EmptyView(
                dashboard,
                palette,
                "Search a city to begin",
                "Your next forecast is a search away. Add one destination or several above.",
            )
            empty.grid(row=0, column=0, columnspan=2, sticky="nsew", padx=3, pady=4)
            return

        first_city_row = 0
        self._render_city_section(
            dashboard,
            self._current_weather[0],
            first_city_row,
        )

        secondary = self._current_weather[1:]
        if secondary:
            ctk.CTkLabel(
                dashboard,
                text="Your other places",
                font=(FONT, 15, "bold"),
                text_color=palette.text,
                anchor="w",
            ).grid(row=3, column=0, columnspan=2, sticky="w", padx=4, pady=(12, 8))
        for index, weather in enumerate(secondary):
            self._render_city_section(
                dashboard,
                weather,
                4 + index * 3,
            )

    def _render_city_section(self, dashboard, weather, row):
        palette = self.theme.palette
        city = weather.get("city", "Unknown city")
        hero = HeroCard(dashboard, palette, self.theme)
        hero.update_weather(weather)
        hero.grid(
            row=row,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=3,
            pady=(0, 15),
        )
        DailyRangeCard(dashboard, palette, weather).grid(
            row=row + 1,
            column=0,
            sticky="nsew",
            padx=(4, 7),
            pady=(0, 10),
        )
        TodayCard(
            dashboard,
            palette,
            weather,
            on_forecast=lambda: self.navigate("forecast"),
        ).grid(
            row=row + 1,
            column=1,
            sticky="nsew",
            padx=(7, 4),
            pady=(0, 10),
        )

        forecast = next(
            (
                data
                for forecast_city, data in self._current_forecasts
                if forecast_city.casefold() == city.casefold()
            ),
            None,
        )
        if forecast is not None:
            outlook = ForecastView(dashboard, palette, city, forecast)
        else:
            outlook = ctk.CTkFrame(
                dashboard,
                corner_radius=18,
                fg_color=palette.surface,
                border_width=1,
                border_color=palette.border,
            )
            outlook.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(
                outlook,
                text=f"7-day outlook · {city}",
                font=(FONT, 13, "bold"),
                text_color=palette.text,
                anchor="w",
            ).grid(row=0, column=0, sticky="w", padx=17, pady=(13, 2))
            ctk.CTkLabel(
                outlook,
                text="Open the forecast to load the latest daily outlook.",
                font=(FONT, 9),
                text_color=palette.muted,
                anchor="w",
            ).grid(row=1, column=0, sticky="w", padx=17, pady=(0, 12))
            ctk.CTkButton(
                outlook,
                text="See 7-day forecast  →",
                command=lambda: self.navigate("forecast"),
                height=31,
                width=160,
                corner_radius=10,
                fg_color=palette.accent,
                hover_color=palette.accent_hover,
                text_color=palette.accent_text,
                font=(FONT, 9, "bold"),
            ).grid(row=0, column=1, rowspan=2, padx=14, pady=12)
        outlook.grid(
            row=row + 2,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=4,
            pady=(7, 10),
        )

    def _render_forecasts(self):
        if not self._current_forecasts:
            self._render_component(
                EmptyView,
                "No forecast loaded",
                "Enter a destination and choose Forecast to load its seven-day outlook.",
            )
            return
        forecasts = ctk.CTkScrollableFrame(
            self.page_host,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color=self.theme.palette.border,
            scrollbar_button_hover_color=self.theme.palette.muted,
        )
        forecasts.grid(row=0, column=0, sticky="nsew")
        forecasts.grid_columnconfigure(0, weight=1)
        for index, (city, data) in enumerate(self._current_forecasts):
            view = ForecastView(forecasts, self.theme.palette, city, data)
            view.grid(row=index, column=0, sticky="nsew", pady=(0, 20))

    def _show_loading(self, message):
        for child in self.page_host.winfo_children():
            child.destroy()
        loading = ctk.CTkFrame(self.page_host, fg_color="transparent")
        loading.grid(row=0, column=0, sticky="nsew")
        loading.grid_columnconfigure((0, 1), weight=1)
        loading.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            loading,
            text=message,
            font=(FONT, 12, "bold"),
            text_color=self.theme.palette.muted,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(8, 16))
        for index in range(4):
            skeleton = ctk.CTkFrame(
                loading,
                height=170,
                corner_radius=20,
                fg_color=self.theme.palette.surface,
                border_width=1,
                border_color=self.theme.palette.border,
            )
            skeleton.grid(
                row=1 + index // 2,
                column=index % 2,
                sticky="nsew",
                padx=5,
                pady=5,
            )
            skeleton.grid_propagate(False)
            ctk.CTkProgressBar(
                skeleton,
                mode="indeterminate",
                height=5,
                progress_color=self.theme.palette.accent,
            ).pack(fill="x", padx=20, pady=(26, 22))
            skeleton.winfo_children()[0].start()
            for width in (0.72, 0.48, 0.84):
                ctk.CTkFrame(
                    skeleton,
                    height=11,
                    corner_radius=6,
                    fg_color=self.theme.palette.elevated,
                ).place(relx=0.1, rely=0.3 + width * 0.42, relwidth=width)

    def _log(self, message, severity="info"):
        self._activity_entries.append((message, severity))
        if len(self._activity_entries) > 200:
            self._activity_entries = self._activity_entries[-200:]
        if hasattr(self, "activity") and self.activity.winfo_exists():
            self.activity.add(message, severity)

    def toggle_activity(self):
        if not hasattr(self, "activity"):
            return
        self._drawer_open = not self._drawer_open
        if self._drawer_open:
            self.activity.grid()
        else:
            self.activity.grid_remove()

    def toggle_theme(self):
        self.theme.toggle()
        drawer_open = self._drawer_open
        self.shell.destroy()
        self._build_shell()
        if drawer_open:
            self.activity.grid()
        self._log(f"Switched to {self.theme.mode} appearance.", "info")

    def navigate(self, page, city=None):
        if city:
            self.history_city_var.set(city)
        self._active_view = page
        self.sidebar.set_active(page)
        if page == "dashboard":
            self._render_current_page()
            return
        if page == "history":
            selected = self._selected_city()
            if selected:
                self._start_background_task(
                    f"Loading saved observations for {selected}",
                    lambda: self._load_history(selected),
                    self._show_history,
                )
        elif page == "forecast":
            cities = self._parse_cities()
            if not cities:
                selected = self._selected_city()
                if selected:
                    cities = [selected]
            if cities:
                self._start_background_task(
                    "Loading the seven-day outlook",
                    lambda: self._load_forecasts(cities),
                    self._show_forecasts,
                )
            else:
                self._show_notice("Select or enter a city to view forecast.")
        elif page == "compare":
            self._start_background_task(
                "Comparing latest saved city readings",
                self._load_city_comparison,
                self._show_city_comparison,
            )
        elif page == "trend":
            selected = self._selected_city()
            if selected:
                self._start_background_task(
                    f"Loading temperature history for {selected}",
                    lambda: self._load_city_history_for_graph(selected),
                    self._show_history_graph,
                )

    def fetch_live_weather(self):
        cities = self._parse_cities()
        if not cities:
            return
        self._start_background_task(
            f"Fetching weather for {', '.join(cities)}",
            lambda: self._fetch_and_save(cities),
            self._show_live_results,
        )

    def _parse_cities(self):
        raw = self.city_var.get().strip()
        cities = []
        seen = set()
        for part in raw.split(","):
            city = part.strip()
            if not city:
                continue
            key = city.casefold()
            if key not in seen:
                cities.append(city)
                seen.add(key)
        if not cities:
            self._log("Add at least one city name to continue.", "warning")
            self._show_notice("Enter a city name before fetching weather.")
            return []
        return cities

    def _clear_stale_search(self):
        self.city_var.set("")
        self._update_search_placeholder()

    def _show_notice(self, message):
        if self._notice is not None and self._notice.winfo_exists():
            self._notice.destroy()

        if hasattr(self, "search_group") and self.search_group.winfo_exists():
            parent = self.search_group
            x_pos = 0
            y_pos = 46
            fg_color = "#111111"
            text_color = "white"
            border_color = "#222222"
            radius = 10
        else:
            parent = self.page_host
            x_pos = None
            y_pos = None
            fg_color = self.theme.palette.surface
            text_color = self.theme.palette.text
            border_color = self.theme.palette.accent
            radius = 14

        notice = ctk.CTkFrame(
            parent,
            width=230 if x_pos is not None else None,
            height=32 if x_pos is not None else None,
            corner_radius=radius,
            fg_color=fg_color,
            border_width=1 if x_pos is None else 0,
            border_color=border_color,
        )
        ctk.CTkLabel(
            notice,
            text=message,
            font=(FONT, 11 if x_pos is not None else 13, "bold"),
            text_color=text_color,
        ).pack(padx=12 if x_pos is not None else 20, pady=7 if x_pos is not None else 12)

        if x_pos is not None:
            notice.place(x=x_pos, y=y_pos)
        else:
            notice.place(relx=0.5, rely=0.08, anchor="n")
        notice.lift()
        self._notice = notice
        self.root.after(3500, self._dismiss_notice, notice)

    def _dismiss_notice(self, notice):
        if notice.winfo_exists():
            notice.destroy()
        if self._notice is notice:
            self._notice = None

    def _selected_city(self):
        city = self.history_city_var.get().strip()
        if not city:
            cities = self._parse_cities()
            if cities:
                city = cities[0]
                self.history_city_var.set(city)
        if not city:
            self._log("Select a saved city or enter a destination first.", "warning")
        return city

    def _start_background_task(self, status, worker, success_handler):
        if self._busy:
            return
        self._busy = True
        self._success_handler = success_handler
        self.status_var.set(status)
        self.fetch_button.configure(state="disabled", text="Fetching weather...")
        self.refresh_button.configure(state="disabled")
        self._log(status + "…", "info")
        self._show_loading(status)

        def run():
            try:
                self._worker_queue.put(("success", worker()))
            except Exception as error:
                self._worker_queue.put(("error", error))

        threading.Thread(target=run, daemon=True).start()
        self.root.after(100, self._check_background_task)

    def _check_background_task(self):
        try:
            result_type, result = self._worker_queue.get_nowait()
        except queue.Empty:
            if self.root.winfo_exists():
                self.root.after(100, self._check_background_task)
            return

        try:
            if result_type == "success":
                self._success_handler(result)
            else:
                message = self._friendly_error(result)
                self.status_var.set(message)
                self._log(message, "error")
                if "not found" in message.casefold() or "could not connect" in message.casefold() or "timed out" in message.casefold():
                    self._clear_stale_search()
                if self._active_view == "dashboard" and not self._current_weather:
                    for child in self.page_host.winfo_children():
                        child.destroy()
                    error_view = ErrorView(
                        self.page_host,
                        self.theme.palette,
                        "Weather unavailable right now",
                        message,
                    )
                    error_view.grid(row=0, column=0, sticky="nsew")
                else:
                    self._render_current_page()
        except Exception as error:
            message = self._friendly_error(error)
            self.status_var.set("Could not display the result")
            self._log(message, "error")
            self._render_current_page()
        finally:
            self._busy = False
            self.fetch_button.configure(state="normal", text="Fetch live weather")
            self.refresh_button.configure(state="normal")

    @staticmethod
    def _friendly_error(error):
        if isinstance(error, ValueError):
            return str(error)
        if isinstance(error, requests.exceptions.Timeout):
            return "The weather service timed out. Please try again."
        if isinstance(error, requests.exceptions.RequestException):
            return "Could not connect to Open-Meteo. Check your internet connection."
        if isinstance(error, sqlite3.Error):
            return "The weather database could not be read. Please try again."
        if isinstance(error, FileNotFoundError):
            return "The project's existing weather database could not be found."
        return f"Could not complete the request: {error}"

    @staticmethod
    def _fetch_and_save(cities):
        if not DB_PATH.is_file():
            raise FileNotFoundError(f"Existing database was not found: {DB_PATH}")
        live_results, fetch_errors, save_errors, saved_counts = [], [], [], {}
        connection = sqlite3.connect(str(DB_PATH))
        try:
            workers = min(weather_threading.MAX_WORKERS, len(cities))
            with ThreadPoolExecutor(max_workers=workers) as pool:
                futures = {
                    pool.submit(weather_threading.fetch_city, city): city
                    for city in cities
                }
                for future in as_completed(futures):
                    city = futures[future]
                    try:
                        result = future.result()
                    except Exception as error:
                        fetch_errors.append((city, str(error)))
                        continue
                    live_results.append(result["live"])
                    try:
                        info = result["info"]
                        data = result["history"]
                        today = data["current"]["time"][:10]
                        city_id = weather_basic.save_city(connection, info)
                        hours = weather_basic.save_hourly(
                            connection, city_id, data["hourly"], today
                        )
                        days = weather_basic.save_daily(
                            connection, city_id, data["daily"], today
                        )
                        connection.commit()
                        saved_counts[info["name"]] = (hours, days)
                    except (sqlite3.Error, KeyError, TypeError, ValueError) as error:
                        connection.rollback()
                        save_errors.append((city, str(error)))
        finally:
            connection.close()
        return live_results, fetch_errors, save_errors, saved_counts

    def _show_live_results(self, result):
        live, fetch_errors, save_errors, saved = result
        self._current_weather = sorted(
            live, key=lambda item: item.get("city", "").casefold()
        )
        if self._current_weather:
            self.city_var.set("")
            self._update_search_placeholder()
        if self._current_weather:
            self.history_city_var.set(self._current_weather[0].get("city", ""))
        for weather in self._current_weather:
            city = weather.get("city", "Unknown city")
            if city in saved:
                hours, days = saved[city]
                self._log(
                    f"{city}: updated {hours} hourly and {days} daily history rows.",
                    "success",
                )
        for city, message in fetch_errors:
            self._log(f"{city}: {message}", "error")
        for city, message in save_errors:
            self._log(f"Could not save {city}: {message}", "error")
        self._refresh_city_choices()
        self._active_view = "dashboard"
        self.sidebar.set_active("dashboard")
        self.status_var.set(
            f"{len(self._current_weather)} cities updated · "
            f"{len(fetch_errors)} fetch errors"
        )
        if not self._current_weather and fetch_errors:
            detail = fetch_errors[0][1]
            if "not found" in detail.casefold():
                title = "We couldn't find that city"
                description = f"{fetch_errors[0][0]} was not recognized. Check the spelling and try again."
            elif any(
                phrase in detail.casefold()
                for phrase in ("connection", "timeout", "timed out", "network")
            ):
                title = "Weather service is out of reach"
                description = "Check your internet connection and try the live weather request again."
            else:
                title = "No weather readings returned"
                description = detail
            for child in self.page_host.winfo_children():
                child.destroy()
            error_view = ErrorView(
                self.page_host,
                self.theme.palette,
                title,
                description,
            )
            error_view.grid(row=0, column=0, sticky="nsew")
        else:
            self._render_current_page()

    def _prune_invalid_saved_cities(self):
        if not DB_PATH.is_file():
            return
        connection = sqlite3.connect(str(DB_PATH))
        try:
            rows = connection.execute(
                "SELECT city_id, name FROM cities ORDER BY city_id"
            ).fetchall()
            invalid_ids = []
            for city_id, name in rows:
                if not name or not name.strip():
                    invalid_ids.append(city_id)
                    continue
                try:
                    weather_basic.get_city_info(name)
                except Exception:
                    invalid_ids.append(city_id)
            for city_id in invalid_ids:
                connection.execute(
                    "DELETE FROM hourly_weather WHERE city_id = ?",
                    (city_id,),
                )
                connection.execute(
                    "DELETE FROM daily_weather WHERE city_id = ?",
                    (city_id,),
                )
                connection.execute(
                    "DELETE FROM cities WHERE city_id = ?",
                    (city_id,),
                )
            connection.commit()
        except sqlite3.Error as error:
            connection.rollback()
            self._log(f"Could not validate saved city data: {error}", "error")
        finally:
            connection.close()

    def _refresh_city_choices(self):
        if not DB_PATH.is_file():
            self.sidebar.set_cities([])
            return
        try:
            self._prune_invalid_saved_cities()
        except Exception as error:
            self._log(f"Saved city validation was skipped: {error}", "warning")
        connection = None
        try:
            connection = sqlite3.connect(str(DB_PATH))
            rows = connection.execute(
                "SELECT DISTINCT name FROM cities ORDER BY name COLLATE NOCASE"
            ).fetchall()
            self._saved_cities = [row[0] for row in rows if row[0] and row[0].strip()]
            self.sidebar.set_cities(self._saved_cities)
        except sqlite3.Error as error:
            self._log(f"Could not load saved city names: {error}", "error")
        finally:
            if connection is not None:
                connection.close()

    @staticmethod
    def _load_history(city):
        if not DB_PATH.is_file():
            raise FileNotFoundError(DB_PATH)
        connection = sqlite3.connect(str(DB_PATH))
        try:
            return connection.execute(
                """SELECT c.name, c.country, h.obs_time, h.temperature, h.humidity,
                          h.wind_speed, h.condition
                   FROM hourly_weather AS h
                   JOIN cities AS c ON c.city_id = h.city_id
                   WHERE c.name = ? COLLATE NOCASE
                   ORDER BY h.obs_time""",
                (city,),
            ).fetchall()
        finally:
            connection.close()

    def _show_history(self, rows):
        self._selected_history = rows
        self._active_view = "history"
        city = rows[0][0] if rows else self.history_city_var.get()
        self.history_city_var.set(city)
        self.status_var.set(
            f"{len(rows)} saved observations · {city}" if rows else f"No saved history for {city}"
        )
        self._log(
            f"Loaded {len(rows)} historical observations for {city}."
            if rows else f"No saved history exists yet for {city}.",
            "success" if rows else "warning",
        )
        self._render_current_page()

    @staticmethod
    def _load_forecasts(cities):
        forecasts, errors = [], []
        for city in cities:
            try:
                forecasts.append((city, weather_api.fetch_forecast(city)))
            except Exception as error:
                errors.append((city, str(error)))
        return forecasts, errors

    def _show_forecasts(self, result):
        forecasts, errors = result
        self._current_forecasts = forecasts
        self._active_view = "forecast"
        for city, _ in forecasts:
            self._log(f"Loaded the seven-day outlook for {city}.", "success")
        for city, error in errors:
            self._log(f"Forecast unavailable for {city}: {error}", "error")
        self.status_var.set(
            f"Forecasts loaded for {len(forecasts)} cities · {len(errors)} errors"
        )
        self._render_current_page()

    @staticmethod
    def _load_city_comparison():
        if not DB_PATH.is_file():
            raise FileNotFoundError(DB_PATH)
        connection = sqlite3.connect(str(DB_PATH))
        try:
            return connection.execute(
                """SELECT c.name, c.country, h.temperature, h.obs_time
                   FROM cities AS c
                   JOIN hourly_weather AS h ON h.city_id = c.city_id
                   WHERE h.temperature IS NOT NULL
                     AND h.obs_time = (
                         SELECT MAX(recent.obs_time)
                         FROM hourly_weather AS recent
                         WHERE recent.city_id = c.city_id
                           AND recent.temperature IS NOT NULL
                     )
                   ORDER BY c.name COLLATE NOCASE"""
            ).fetchall()
        finally:
            connection.close()

    def _show_city_comparison(self, rows):
        self._compare_rows = rows
        self._active_view = "compare"
        self.status_var.set(f"Comparing {len(rows)} cities with saved readings")
        self._log(f"Loaded saved comparison data for {len(rows)} cities.", "success")
        self._render_current_page()

    @staticmethod
    def _load_city_history_for_graph(city):
        if not DB_PATH.is_file():
            raise FileNotFoundError(DB_PATH)
        connection = sqlite3.connect(str(DB_PATH))
        try:
            return connection.execute(
                """SELECT h.obs_time, h.temperature
                   FROM hourly_weather AS h
                   JOIN cities AS c ON c.city_id = h.city_id
                   WHERE c.name = ? COLLATE NOCASE
                     AND h.temperature IS NOT NULL
                   ORDER BY h.obs_time""",
                (city,),
            ).fetchall()
        finally:
            connection.close()

    def _show_history_graph(self, rows):
        self._trend_rows = rows
        self._active_view = "trend"
        city = self.history_city_var.get()
        self.status_var.set(f"{len(rows)} temperature readings · {city}")
        self._log(f"Loaded {len(rows)} temperature readings for {city}.", "success")
        self._render_current_page()

    def run(self):
        self.root.mainloop()


def main():
    WeatherApp().run()


if __name__ == "__main__":
    main()
