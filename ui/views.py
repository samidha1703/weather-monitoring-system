"""CustomTkinter content views and theme-matched embedded Matplotlib charts."""

from datetime import datetime
import tkinter as tk
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from matplotlib.figure import Figure


FONT = "Segoe UI Variable"


class EmptyView(ctk.CTkFrame):
    def __init__(self, master, palette, title, description):
        super().__init__(master, fg_color="transparent")
        card = ctk.CTkFrame(
            self,
            corner_radius=24,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        card.pack(fill="both", expand=True, padx=4, pady=4)
        ctk.CTkLabel(
            card,
            text="☁",
            font=(FONT, 56),
            text_color=palette.accent,
        ).pack(pady=(70, 10))
        ctk.CTkLabel(
            card,
            text=title,
            font=(FONT, 22, "bold"),
            text_color=palette.text,
        ).pack(pady=(0, 7))
        ctk.CTkLabel(
            card,
            text=description,
            font=(FONT, 15),
            text_color=palette.control_text,
            wraplength=480,
            justify="center",
        ).pack(padx=30, pady=(0, 70))


class ErrorView(ctk.CTkFrame):
    def __init__(self, master, palette, title, description):
        super().__init__(master, fg_color="transparent")
        card = ctk.CTkFrame(
            self,
            corner_radius=24,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        card.pack(fill="both", expand=True, padx=4, pady=4)
        ctk.CTkLabel(
            card,
            text="!",
            width=58,
            height=58,
            corner_radius=20,
            fg_color="#FCE8E5",
            text_color="#C95642",
            font=(FONT, 28, "bold"),
        ).pack(pady=(80, 14))
        ctk.CTkLabel(
            card,
            text=title,
            font=(FONT, 21, "bold"),
            text_color=palette.text,
        ).pack(pady=(0, 7))
        ctk.CTkLabel(
            card,
            text=description,
            font=(FONT, 12),
            text_color=palette.muted,
            wraplength=480,
            justify="center",
        ).pack(padx=30)


class ForecastView(ctk.CTkFrame):
    """Seven daily summaries from the existing forecast API."""

    def __init__(self, master, palette, city, forecast):
        super().__init__(master, fg_color="transparent")
        self.palette = palette
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        if not forecast.get("time"):
            self._heading(city)
            EmptyView(
                self,
                palette,
                "Forecast unavailable",
                "The weather service did not return forecast days for this city.",
            ).grid(row=1, column=0, sticky="nsew")
            return

        card = ctk.CTkFrame(
            self,
            corner_radius=19,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        card.grid(row=0, column=0, sticky="ew")
        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(13, 5))
        ctk.CTkLabel(
            header,
            text=f"7-day outlook · {city}",
            font=(FONT, 15, "bold"),
            text_color=palette.text,
            anchor="w",
        ).pack(side="left")
        ctk.CTkLabel(
            header,
            text="DAILY HIGH / LOW",
            font=(FONT, 9, "bold"),
            text_color=palette.muted,
        ).pack(side="right")

        highs = [
            value for value in forecast.get("temperature_2m_max", [])
            if value is not None
        ]
        lows = [
            value for value in forecast.get("temperature_2m_min", [])
            if value is not None
        ]
        low_bound = min(lows, default=0)
        high_bound = max(highs, default=1)
        span = max(high_bound - low_bound, 1)
        days = ctk.CTkFrame(card, fg_color="transparent")
        days.pack(fill="x", padx=8, pady=(0, 9))
        forecast_days = forecast["time"][:7]
        for index, date_text in enumerate(forecast_days):
            days.grid_columnconfigure(index, weight=1, uniform="forecast-day")
            high = self._value(forecast, "temperature_2m_max", index)
            low = self._value(forecast, "temperature_2m_min", index)
            chance = self._value(forecast, "precipitation_probability_max", index)
            date = datetime.strptime(date_text, "%Y-%m-%d")
            row = ctk.CTkFrame(
                days,
                fg_color=palette.elevated if index == 0 else "transparent",
                corner_radius=13,
            )
            row.grid(row=0, column=index, sticky="nsew", padx=2, pady=3)
            ctk.CTkLabel(
                row,
                text="Today" if index == 0 else date.strftime("%a"),
                font=(FONT, 10, "bold"),
                text_color=palette.text,
            ).pack(pady=(10, 5))
            ctk.CTkLabel(
                row,
                text=date.strftime("%d %b"),
                font=(FONT, 9),
                text_color=palette.muted,
            ).pack(pady=(0, 7))
            ctk.CTkLabel(
                row,
                text=f"{self._display(high)}°",
                font=(FONT, 16, "bold"),
                text_color=palette.text,
            ).pack(pady=(0, 0))
            ctk.CTkLabel(
                row,
                text=f"Low {self._display(low)}°",
                font=(FONT, 10),
                text_color=palette.muted,
            ).pack(pady=(0, 6))
            bar = ctk.CTkFrame(
                row,
                height=5,
                corner_radius=6,
                fg_color=palette.border,
            )
            bar.pack(fill="x", padx=10, pady=(0, 7))
            if low is not None and high is not None:
                extent = max(0.18, min(1.0, (high - low) / span))
                ctk.CTkFrame(
                    bar,
                    height=5,
                    corner_radius=6,
                    fg_color=palette.accent,
                ).place(relx=0, rely=0, relwidth=extent, relheight=1)
            ctk.CTkLabel(
                row,
                text=f"{chance}% rain" if chance is not None else "Rain —",
                font=(FONT, 10),
                text_color=palette.accent,
            ).pack(pady=(0, 9))

        ctk.CTkLabel(
            self,
            text="Daily outlook · Open-Meteo",
            font=(FONT, 10),
            text_color=palette.muted,
        ).grid(row=2, column=0, sticky="e", pady=(7, 0))

    @staticmethod
    def _value(data, key, index):
        values = data.get(key, [])
        return values[index] if index < len(values) else None

    @staticmethod
    def _display(value):
        return "—" if value is None else f"{value:.0f}"

    def _heading(self, city):
        ctk.CTkLabel(
            self,
            text=f"{city} · 7-day forecast",
            font=(FONT, 26, "bold"),
            text_color=self.palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=4, pady=(5, 0))


class CompareView(ctk.CTkFrame):
    def __init__(self, master, palette, rows):
        super().__init__(master, fg_color="transparent")
        self.palette = palette
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(
            self,
            text="City comparison",
            font=(FONT, 26, "bold"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=4)
        if len(rows) < 2:
            EmptyView(
                self,
                palette,
                "Add another saved city",
                "Compare needs at least two cities with real saved temperature readings.",
            ).grid(row=1, column=0, sticky="nsew", pady=(14, 0))
            return

        city_cards = ctk.CTkScrollableFrame(
            self,
            orientation="horizontal",
            height=142,
            corner_radius=20,
            fg_color="transparent",
            scrollbar_button_color=palette.border,
            scrollbar_button_hover_color=palette.muted,
        )
        city_cards.grid(row=1, column=0, sticky="ew", pady=(13, 12))
        for name, country, temperature, timestamp in rows:
            card = ctk.CTkFrame(
                city_cards,
                width=175,
                height=122,
                corner_radius=18,
                fg_color=palette.surface,
                border_width=1,
                border_color=palette.border,
            )
            card.pack(side="left", padx=5, pady=3)
            card.pack_propagate(False)
            ctk.CTkLabel(
                card,
                text=f"{name}, {country}" if country else name,
                font=(FONT, 12, "bold"),
                text_color=palette.text,
                anchor="w",
            ).pack(fill="x", padx=13, pady=(11, 0))
            ctk.CTkLabel(
                card,
                text=f"{temperature:.1f}°",
                font=(FONT, 35),
                text_color=palette.accent,
                anchor="w",
            ).pack(fill="x", padx=11)
            ctk.CTkLabel(
                card,
                text=timestamp,
                font=(FONT, 10),
                text_color=palette.muted,
                anchor="w",
            ).pack(fill="x", padx=13)

        plot_frame = ctk.CTkFrame(
            self,
            corner_radius=20,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        plot_frame.grid(row=2, column=0, sticky="nsew")
        figure = Figure(figsize=(8, 4), dpi=100, facecolor=palette.surface)
        axes = figure.add_subplot(111)
        names = [row[0] for row in rows]
        temps = [row[2] for row in rows]
        bars = axes.bar(names, temps, color=palette.chart_accent, width=0.58)
        for bar in bars:
            bar.set_edgecolor(palette.chart_accent)
            bar.set_linewidth(0)
        self._style_axes(axes, palette)
        axes.set_title("Latest saved temperatures", color=palette.text, loc="left", pad=18)
        axes.set_ylabel("Temperature · °C", color=palette.muted)
        axes.tick_params(axis="x", rotation=16)
        figure.tight_layout(pad=2)
        chart = FigureCanvasTkAgg(figure, master=plot_frame)
        chart.draw()
        chart.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=8)

    @staticmethod
    def _style_axes(axes, palette):
        axes.set_facecolor(palette.surface)
        axes.spines["top"].set_visible(False)
        axes.spines["right"].set_visible(False)
        axes.spines["left"].set_color(palette.border)
        axes.spines["bottom"].set_color(palette.border)
        axes.tick_params(colors=palette.muted, labelsize=10)
        axes.grid(axis="y", color=palette.chart_grid, linewidth=0.8)
        axes.set_axisbelow(True)


class TrendView(ctk.CTkFrame):
    def __init__(self, master, palette, city, rows):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(
            self,
            text=f"Temperature trend · {city}",
            font=(FONT, 26, "bold"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=4)
        if len(rows) < 2:
            EmptyView(
                self,
                palette,
                "Not enough readings yet",
                "Fetch and save weather history for this city to build its temperature trend.",
            ).grid(row=1, column=0, sticky="nsew", pady=(14, 0))
            return

        chart_card = ctk.CTkFrame(
            self,
            corner_radius=22,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
        )
        chart_card.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        timestamps = [datetime.fromisoformat(row[0]) for row in rows]
        temperatures = [row[1] for row in rows]
        figure = Figure(figsize=(8, 5), dpi=100, facecolor=palette.surface)
        axes = figure.add_subplot(111)
        axes.plot(
            timestamps,
            temperatures,
            color=palette.accent,
            linewidth=2.8,
            solid_capstyle="round",
        )
        for alpha in (0.05, 0.08, 0.11, 0.15):
            axes.fill_between(
                timestamps,
                temperatures,
                min(temperatures) - 1,
                color=palette.accent,
                alpha=alpha,
                linewidth=0,
            )
        marker, = axes.plot(
            timestamps,
            temperatures,
            linestyle="",
            marker="o",
            markersize=4,
            color=palette.accent,
            alpha=0.75,
        )
        annotation = axes.annotate(
            "",
            xy=(0, 0),
            xytext=(12, 12),
            textcoords="offset points",
            bbox={"boxstyle": "round,pad=0.45", "fc": palette.elevated, "ec": palette.border},
            color=palette.text,
            fontsize=10,
        )
        annotation.set_visible(False)

        def on_hover(event):
            if event.inaxes != axes:
                if annotation.get_visible():
                    annotation.set_visible(False)
                    figure.canvas.draw_idle()
                return
            contains, details = marker.contains(event)
            if contains and details.get("ind"):
                index = details["ind"][0]
                annotation.xy = (timestamps[index], temperatures[index])
                annotation.set_text(
                    f"{timestamps[index]:%d %b, %H:%M}\n{temperatures[index]:.1f} °C"
                )
                annotation.set_visible(True)
            else:
                annotation.set_visible(False)
            figure.canvas.draw_idle()

        figure.canvas.mpl_connect("motion_notify_event", on_hover)
        axes.set_title("Temperature history", color=palette.text, loc="left", pad=18)
        axes.set_ylabel("Temperature · °C", color=palette.muted)
        axes.xaxis.set_major_locator(AutoDateLocator())
        axes.xaxis.set_major_formatter(ConciseDateFormatter(axes.xaxis.get_major_locator()))
        CompareView._style_axes(axes, palette)
        figure.tight_layout(pad=2)
        chart = FigureCanvasTkAgg(figure, master=chart_card)
        chart.draw()
        chart.get_tk_widget().pack(fill="both", expand=True, padx=12, pady=10)


class HistoryView(ctk.CTkFrame):
    def __init__(self, master, palette, city, rows):
        super().__init__(master, fg_color="transparent")
        self.palette = palette
        self.rows = rows
        self.sort_column = 0
        self.sort_reverse = True
        self.page = 0
        self.page_size = 30
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            header,
            text=f"Weather history · {city}",
            font=(FONT, 27, "bold"),
            text_color=palette.text,
            anchor="w",
        ).grid(row=0, column=0, sticky="w")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_rows())
        ctk.CTkEntry(
            header,
            textvariable=self.search_var,
            placeholder_text="Search condition or timestamp",
            width=250,
            height=40,
            corner_radius=12,
            fg_color=palette.surface,
            border_color=palette.border,
            font=(FONT, 11),
        ).grid(row=0, column=1, sticky="e")
        self.count_label = ctk.CTkLabel(
            self,
            text=f"{len(rows)} saved observations",
            font=(FONT, 10),
            text_color=palette.muted,
            anchor="w",
        )
        self.count_label.grid(row=1, column=0, sticky="w", pady=(8, 8))
        if not rows:
            EmptyView(
                self,
                palette,
                "No history for this city yet",
                "Fetch live weather to add its saved observations.",
            ).grid(row=2, column=0, sticky="nsew")
            return
        self.table = ctk.CTkScrollableFrame(
            self,
            corner_radius=18,
            fg_color=palette.surface,
            border_width=1,
            border_color=palette.border,
            scrollbar_button_color=palette.border,
            scrollbar_button_hover_color=palette.muted,
        )
        self.table.grid(row=2, column=0, sticky="nsew")
        paging = ctk.CTkFrame(self, fg_color="transparent")
        paging.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        paging.grid_columnconfigure(0, weight=1)
        self.page_summary = ctk.CTkLabel(
            paging,
            text="",
            font=(FONT, 10),
            text_color=palette.muted,
        )
        self.page_summary.grid(row=0, column=0, sticky="w")
        self.previous_button = ctk.CTkButton(
            paging,
            text="Previous",
            width=92,
            height=36,
            corner_radius=9,
            fg_color=palette.surface,
            hover_color=palette.soft,
            text_color=palette.text,
            border_width=1,
            border_color=palette.border,
            font=(FONT, 10, "bold"),
            command=lambda: self._change_page(-1),
        )
        self.previous_button.grid(row=0, column=1, padx=4)
        self.next_button = ctk.CTkButton(
            paging,
            text="Next",
            width=82,
            height=36,
            corner_radius=9,
            fg_color=palette.surface,
            hover_color=palette.soft,
            text_color=palette.text,
            border_width=1,
            border_color=palette.border,
            font=(FONT, 10, "bold"),
            command=lambda: self._change_page(1),
        )
        self.next_button.grid(row=0, column=2, padx=(4, 0))
        self._render_rows()

    def _render_rows(self):
        if not hasattr(self, "table"):
            return
        for child in self.table.winfo_children():
            child.destroy()
        headings = ("Observation time", "Temperature", "Humidity", "Wind", "Condition")
        weights = (3, 1, 1, 1, 2)
        for column, (heading, weight) in enumerate(zip(headings, weights)):
            self.table.grid_columnconfigure(column, weight=weight)
            button = ctk.CTkButton(
                self.table,
                text=heading + ("  ↓" if self.sort_column == column and self.sort_reverse else ""),
                anchor="w",
                command=lambda column=column: self._sort(column),
                height=34,
                corner_radius=8,
                fg_color=self.palette.elevated,
                hover_color=self.palette.soft,
                text_color=self.palette.muted,
                font=(FONT, 10, "bold"),
            )
            button.grid(row=0, column=column, sticky="ew", padx=2, pady=(2, 6))
        query = self.search_var.get().casefold()
        filtered = [
            row for row in self.rows
            if not query or query in " ".join(str(item) for item in row).casefold()
        ]
        filtered.sort(
            key=lambda row: (
                row[self.sort_column] is None,
                "" if row[self.sort_column] is None else row[self.sort_column],
            ),
            reverse=self.sort_reverse,
        )
        page_count = max(1, (len(filtered) + self.page_size - 1) // self.page_size)
        self.page = min(self.page, page_count - 1)
        start = self.page * self.page_size
        visible = filtered[start:start + self.page_size]
        for row_index, record in enumerate(visible, start=1):
            _, _, timestamp, temperature, humidity, wind, condition = record
            cells = (
                timestamp,
                self._display(temperature, " °C"),
                self._display(humidity, " %"),
                self._display(wind, " km/h"),
                condition or "—",
            )
            background = self.palette.elevated if row_index % 2 == 0 else self.palette.surface
            for column, value in enumerate(cells):
                ctk.CTkLabel(
                    self.table,
                    text=value,
                    anchor="w",
                    font=(FONT, 11),
                    text_color=self.palette.text,
                    fg_color=background,
                    corner_radius=7,
                    padx=9,
                    height=34,
                ).grid(row=row_index, column=column, sticky="ew", padx=2, pady=2)
        visible_end = min(start + len(visible), len(filtered))
        self.count_label.configure(
            text=f"{len(filtered)} of {len(self.rows)} observations"
        )
        self.page_summary.configure(
            text=f"Showing {start + 1 if visible else 0}–{visible_end}"
        )
        self.previous_button.configure(state="normal" if self.page else "disabled")
        self.next_button.configure(
            state="normal" if self.page + 1 < page_count else "disabled"
        )

    def _change_page(self, change):
        self.page += change
        self._render_rows()

    def _sort(self, column):
        if self.sort_column == column:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = column
            self.sort_reverse = False
        self.page = 0
        self._render_rows()

    @staticmethod
    def _display(value, suffix):
        return "—" if value is None else f"{value}{suffix}"
