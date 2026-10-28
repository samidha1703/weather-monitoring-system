# weather-monitoring-system
Python project using weather APIs, multithreading and SQLite

## GUI application

Install the required third-party packages and launch the interface from this
project folder:

```powershell
python -m pip install -r requirements.txt
python app.py
```

The GUI uses CustomTkinter, the existing Open-Meteo integration, and Matplotlib.
Live weather and seven-day forecasts require an internet connection.

## UI

The desktop interface follows a clean weather-dashboard design with a slim
left navigation rail, saved places, a blue animated live-weather hero, and
today/weekly outlook cards. City search, the alert threshold, and the fetch
action are grouped in the header. History, forecast, comparison, temperature
trend, activity log, and light/dark theme controls remain available. Weather
requests continue to run in background threads.

Forecast data is currently provided by the existing API as a seven-day daily
outlook; it does not provide an hourly forecast strip or air-quality/pollen
measurements. The UI presents available daily temperatures and current
conditions instead of inventing those values.

UI components live in `ui/`, and reusable PNG icons are in `assets/icons/`.

## Existing project files

- `weather_api.py` looks up city coordinates and retrieves current weather and
  seven-day forecasts from Open-Meteo.
- `weather_basic.py` defines the SQLite tables and saves historical hourly and
  daily weather rows.
- `weather_threading.py` provides the existing per-city fetch and retry logic.
  The GUI runs city fetches concurrently in background workers and calls
  `weather_basic.py` save functions once for each successful result.
- `queries_basic.sql` contains example queries for the project database.
- `weather_basic.db` stores cities and historical readings. The GUI reuses this
  file and its existing tables; it does not create a replacement database.

See `TESTING.md` for manual test cases.
