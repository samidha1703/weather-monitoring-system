"""Weather Store (basic version)

What this program does
    1. Asks for a city name.
    2. Gets the city's latitude and longitude (Open-Meteo geocoding API).
    3. Gets the last 7 COMPLETED days of weather (today is not included).
    4. Saves it in an SQLite database (3 tables).
    5. Prints daily summaries using SQL queries.

Run:  python weather_basic.py

uses the same api to pull data but may be diff as the orignal file ask data constantly while this code updates every hours 
"""
import sqlite3
import requests

DB_FILE = "weather_basic.db"
PAST_DAYS = 7

# Parameters we ask the API for (same ones as the original code)
HOURLY_FIELDS = (
    "temperature_2m,apparent_temperature,relative_humidity_2m,is_day,"
    "precipitation,rain,showers,snowfall,weather_code,cloud_cover,"
    "pressure_msl,surface_pressure,wind_speed_10m,wind_direction_10m,"
    "wind_gusts_10m,uv_index"
)
DAILY_FIELDS = (
    "temperature_2m_max,temperature_2m_min,precipitation_probability_max,"
    "precipitation_sum,rain_sum,wind_speed_10m_max,uv_index_max,"
    "sunrise,sunset,daylight_duration"
)


# ---------------------------------------------------------------- API part
def get_condition(code):
    """Convert a weather code number into a readable condition."""
    if code == 0:
        return "Clear Sky"
    elif code in [1, 2, 3]:
        return "Cloudy"
    elif code in [45, 48]:
        return "Foggy"
    elif code in [51, 53, 55, 56, 57]:
        return "Drizzle"
    elif code in [61, 63, 65, 66, 67, 80, 81, 82]:
        return "Rainy"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "Snowy"
    elif code in [95, 96, 99]:
        return "Thunderstorm"
    else:
        return "Unknown"


def get_city_info(city):
    """Find the city's name, country, latitude and longitude."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": city, "count": 1, "language": "en", "format": "json"}

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()          # stop if the server sent an error
    data = response.json()               # JSON text -> Python dictionary

    if not data.get("results"):
        raise ValueError("City not found: " + city)

    first = data["results"][0]
    return {
        "name": first["name"],
        "country": first.get("country", ""),
        "latitude": first["latitude"],
        "longitude": first["longitude"],
    }


def get_weather(latitude, longitude):
    """Get the last 7 days (hourly + daily) in ONE request."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m",     # only used to find today's date (never saved or shown)
        "hourly": HOURLY_FIELDS,
        "daily": DAILY_FIELDS,
        "past_days": PAST_DAYS,          # include the previous 7 days
        "forecast_days": 1,              # today is returned too, but we skip it later
        "timezone": "auto",              # times in the city's own time zone
    }
    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


# ----------------------------------------------------------- database part
def create_tables(conn):
    """Create 3 tables: cities, hourly_weather, daily_weather."""
    conn.execute("PRAGMA foreign_keys = ON")    # make SQLite check foreign keys

    conn.execute("""
        CREATE TABLE IF NOT EXISTS cities (
            city_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            country    TEXT,
            latitude   REAL NOT NULL,
            longitude  REAL NOT NULL,
            UNIQUE (name, country)
        )""")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS hourly_weather (
            city_id          INTEGER NOT NULL,
            obs_time         TEXT NOT NULL,
            temperature      REAL,
            feels_like       REAL,
            humidity         REAL CHECK (humidity BETWEEN 0 AND 100),
            is_day           INTEGER,
            precipitation    REAL,
            rain             REAL,
            showers          REAL,
            snowfall         REAL,
            weather_code     INTEGER,
            condition        TEXT,
            cloud_cover      REAL,
            pressure_msl     REAL,
            surface_pressure REAL,
            wind_speed       REAL,
            wind_direction   REAL,
            wind_gusts       REAL,
            uv_index         REAL,
            PRIMARY KEY (city_id, obs_time),
            FOREIGN KEY (city_id) REFERENCES cities (city_id)
        )""")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_weather (
            city_id           INTEGER NOT NULL,
            day               TEXT NOT NULL,
            max_temp          REAL,
            min_temp          REAL,
            rain_probability  REAL,
            precipitation_sum REAL,
            rain_sum          REAL,
            max_wind          REAL,
            max_uv            REAL,
            sunrise           TEXT,
            sunset            TEXT,
            daylight_hours    REAL,
            PRIMARY KEY (city_id, day),
            FOREIGN KEY (city_id) REFERENCES cities (city_id)
        )""")


def save_city(conn, info):
    """Insert the city (if new) and return its city_id."""
    conn.execute(
        "INSERT OR IGNORE INTO cities (name, country, latitude, longitude) "
        "VALUES (?, ?, ?, ?)",
        (info["name"], info["country"], info["latitude"], info["longitude"]))

    row = conn.execute(
        "SELECT city_id FROM cities WHERE name = ? AND country = ?",
        (info["name"], info["country"])).fetchone()
    return row[0]


def save_hourly(conn, city_id, hourly, today):
    """Save one row per hour for the past days only. Today is skipped."""
    count = 0
    for i in range(len(hourly["time"])):
        obs_time = hourly["time"][i]

        if obs_time[:10] >= today:       # first 10 characters = the date; skip today
            continue

        code = hourly["weather_code"][i]
        conn.execute(
            """INSERT OR REPLACE INTO hourly_weather
               (city_id, obs_time, temperature, feels_like, humidity, is_day,
                precipitation, rain, showers, snowfall, weather_code, condition,
                cloud_cover, pressure_msl, surface_pressure, wind_speed,
                wind_direction, wind_gusts, uv_index)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (city_id, obs_time,
             hourly["temperature_2m"][i],
             hourly["apparent_temperature"][i],
             hourly["relative_humidity_2m"][i],
             hourly["is_day"][i],
             hourly["precipitation"][i],
             hourly["rain"][i],
             hourly["showers"][i],
             hourly["snowfall"][i],
             code,
             get_condition(code),
             hourly["cloud_cover"][i],
             hourly["pressure_msl"][i],
             hourly["surface_pressure"][i],
             hourly["wind_speed_10m"][i],
             hourly["wind_direction_10m"][i],
             hourly["wind_gusts_10m"][i],
             hourly["uv_index"][i]))
        count = count + 1
    return count


def save_daily(conn, city_id, daily, today):
    """Save one row per COMPLETED day (today is not finished, so it is skipped)."""
    count = 0
    for i in range(len(daily["time"])):
        day = daily["time"][i]

        if day >= today:
            continue

        seconds = daily["daylight_duration"][i]
        hours = round(seconds / 3600, 2) if seconds is not None else None

        conn.execute(
            """INSERT OR REPLACE INTO daily_weather
               (city_id, day, max_temp, min_temp, rain_probability,
                precipitation_sum, rain_sum, max_wind, max_uv,
                sunrise, sunset, daylight_hours)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (city_id, day,
             daily["temperature_2m_max"][i],
             daily["temperature_2m_min"][i],
             daily["precipitation_probability_max"][i],
             daily["precipitation_sum"][i],
             daily["rain_sum"][i],
             daily["wind_speed_10m_max"][i],
             daily["uv_index_max"][i],
             daily["sunrise"][i],
             daily["sunset"][i],
             hours))
        count = count + 1
    return count


def fmt(value):
    """Show '-' when a value is missing (None), otherwise the value as text."""
    if value is None:
        return "-"
    return str(value)


def show_summary(conn, city_id):
    """Tables 1 and 2: one line per day, calculated from the hourly rows."""
    rows = conn.execute(
        """SELECT substr(obs_time, 1, 10) AS day,
                  ROUND(AVG(temperature), 1), MAX(temperature), MIN(temperature),
                  ROUND(AVG(feels_like), 1), ROUND(AVG(humidity), 1),
                  ROUND(AVG(cloud_cover), 0),
                  ROUND(AVG(pressure_msl), 1), ROUND(AVG(surface_pressure), 1)
           FROM hourly_weather
           WHERE city_id = ?
           GROUP BY day
           ORDER BY day""", (city_id,)).fetchall()

    print("\nTABLE 1: TEMPERATURE, HUMIDITY, CLOUD, PRESSURE (from hourly data)")
    print("Date        Avg C  Max C  Min C  Feels C  Hum %  Cloud %  SeaLevel hPa  Surface hPa")
    for r in rows:
        print(f"{r[0]}  {fmt(r[1]):>5}  {fmt(r[2]):>5}  {fmt(r[3]):>5}  {fmt(r[4]):>7}"
              f"  {fmt(r[5]):>5}  {fmt(r[6]):>7}  {fmt(r[7]):>12}  {fmt(r[8]):>11}")

    rows = conn.execute(
        """SELECT substr(obs_time, 1, 10) AS day,
                  ROUND(AVG(wind_speed), 1), MAX(wind_gusts),
                  ROUND(SUM(precipitation), 1), ROUND(SUM(rain), 1),
                  ROUND(SUM(showers), 1), ROUND(SUM(snowfall), 1),
                  MAX(uv_index)
           FROM hourly_weather
           WHERE city_id = ?
           GROUP BY day
           ORDER BY day""", (city_id,)).fetchall()

    print("\nTABLE 2: WIND, PRECIPITATION, UV (from hourly data)")
    print("Date        AvgWind km/h  MaxGust km/h  Precip mm  Rain mm  Showers mm  Snow cm  MaxUV")
    for r in rows:
        print(f"{r[0]}  {fmt(r[1]):>12}  {fmt(r[2]):>12}  {fmt(r[3]):>9}  {fmt(r[4]):>7}"
              f"  {fmt(r[5]):>10}  {fmt(r[6]):>7}  {fmt(r[7]):>5}")


def show_daily_table(conn, city_id):
    """Table 3: the daily_weather table (completed days only)."""
    rows = conn.execute(
        """SELECT day, max_temp, min_temp, rain_probability, precipitation_sum,
                  rain_sum, max_wind, max_uv, sunrise, sunset, daylight_hours
           FROM daily_weather
           WHERE city_id = ?
           ORDER BY day""", (city_id,)).fetchall()

    print("\nTABLE 3: DAILY VALUES FROM THE API (completed days)")
    print("Date        Max C  Min C  Rain prob %  Precip mm  Rain mm  MaxWind km/h  MaxUV  Sunrise  Sunset  Daylight h")
    for r in rows:
        sunrise = r[8][11:16] if r[8] else "-"      # keep only HH:MM
        sunset = r[9][11:16] if r[9] else "-"
        print(f"{r[0]}  {fmt(r[1]):>5}  {fmt(r[2]):>5}  {fmt(r[3]):>11}  {fmt(r[4]):>9}"
              f"  {fmt(r[5]):>7}  {fmt(r[6]):>12}  {fmt(r[7]):>5}  {sunrise:>7}  {sunset:>6}  {fmt(r[10]):>10}")


# -------------------------------------------------------------------- main
def main():
    city = input("Enter city name: ").strip()
    if city == "":
        print("Error: please enter a city name.")
        return

    conn = sqlite3.connect(DB_FILE)
    try:
        create_tables(conn)

        info = get_city_info(city)
        data = get_weather(info["latitude"], info["longitude"])

        today = data["current"]["time"][:10]   # today's date, e.g. 2026-10-24

        city_id = save_city(conn, info)
        hours_saved = save_hourly(conn, city_id, data["hourly"], today)
        days_saved = save_daily(conn, city_id, data["daily"], today)
        conn.commit()                           # make all changes permanent

        print(f"Saved for {info['name']}, {info['country']}: "
              f"{hours_saved} hourly rows and {days_saved} daily rows (past days only).")
        show_summary(conn, city_id)
        show_daily_table(conn, city_id)

    except requests.exceptions.RequestException as error:
        conn.rollback()
        print("Network or API error:", error)
    except (ValueError, KeyError) as error:
        conn.rollback()
        print("Error:", error)
    except sqlite3.Error as error:
        conn.rollback()
        print("Database error:", error)
    finally:
        conn.close()                            # always close the database


if __name__ == "__main__":
    main()
