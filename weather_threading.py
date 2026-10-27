"""Weather Monitoring System - MULTITHREADING part"""

import queue
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import weather_api
import weather_basic

DB_FILE = weather_basic.DB_FILE
MAX_WORKERS = 5          # number of fetching threads
RETRIES = 2              # tries per city if the network fails
STOP_SIGNAL = None       # put on the queue to tell the writer thread to finish

print_lock = threading.Lock()

def log(message):
    """Thread-safe print: only one thread prints at a time."""
    with print_lock:
        print(message, flush=True)

def fetch_city(city):
    """Runs inside a worker thread. Returns everything needed for one city."""
    last_error = None
    for attempt in range(1, RETRIES + 1):
        try:
            info = weather_basic.get_city_info(city)
            history = weather_basic.get_weather(info["latitude"], info["longitude"])
            live = weather_api.fetch_weather(city)
            log(f"  [{threading.current_thread().name}] fetched {info['name']}")
            return {"info": info, "history": history, "live": live}
        except requests.exceptions.RequestException as error:
            last_error = error
            log(f"  [{threading.current_thread().name}] {city}: network error "
                f"(try {attempt}/{RETRIES})")
            time.sleep(1)
        except ValueError:
            raise                      # city not found: retrying will not help
    raise last_error

def db_writer(results, stats):
    """Runs in ONE separate thread. It is the only thread that touches the DB.

    SQLite connections must be created and used inside the same thread, so the
    connection is opened here and not in main().
    """
    conn = sqlite3.connect(DB_FILE)
    try:
        weather_basic.create_tables(conn)
        while True:
            item = results.get()                  # waits until something arrives
            try:
                if item is STOP_SIGNAL:
                    return
                info, data = item["info"], item["history"]
                today = data["current"]["time"][:10]
                city_id = weather_basic.save_city(conn, info)
                hours = weather_basic.save_hourly(conn, city_id, data["hourly"], today)
                days = weather_basic.save_daily(conn, city_id, data["daily"], today)
                conn.commit()
                stats["hours"] += hours
                stats["days"] += days
                stats["saved"] += 1
                log(f"  [DB-writer] saved {info['name']}: {hours} hourly + {days} daily rows")
            except (sqlite3.Error, KeyError) as error:
                conn.rollback()
                stats["failed"] += 1
                log(f"  [DB-writer] could not save a city: {error}")
            finally:
                results.task_done()
    finally:
        conn.close()

def run_cycle(cities):
    """Fetch all cities in parallel and save them. Returns (stats, live_list)."""
    results = queue.Queue()
    stats = {"saved": 0, "failed": 0, "hours": 0, "days": 0}
    live_data = []

    writer = threading.Thread(target=db_writer, args=(results, stats),
                              name="DB-writer", daemon=True)
    writer.start()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS, thread_name_prefix="Fetch") as pool:
        futures = {pool.submit(fetch_city, city): city for city in cities}
        for future in as_completed(futures):      # in order of finishing
            city = futures[future]
            try:
                result = future.result()
            except Exception as error:            # one bad city must not stop the rest
                stats["failed"] += 1
                log(f"  [error] {city}: {error}")
                continue
            live_data.append(result["live"])
            results.put(result)

    results.join()                                # wait until everything is saved
    results.put(STOP_SIGNAL)                      # tell the writer to stop
    writer.join()
    return stats, live_data

def run_sequential(cities):
    """Same work, one city after another (only used for the time comparison)."""
    for city in cities:
        try:
            fetch_city(city)
        except Exception as error:
            log(f"  [error] {city}: {error}")

#display
def show_live(live_data):
    print("\nLIVE WEATHER (all cities)")
    print(f"{'City':<15}{'Temp C':>8}{'Feels C':>9}{'Hum %':>7}{'Wind km/h':>11}  Condition")
    for w in sorted(live_data, key=lambda x: x["city"].lower()):
        print(f"{w['city']:<15}{w['temperature']:>8}{w['feels_like']:>9}"
              f"{w['humidity']:>7}{w['wind_speed']:>11}  {w['condition']}")

def show_stats(stats, seconds):
    print(f"\nDone in {seconds:.2f} s -> cities saved: {stats['saved']}, "
          f"failed: {stats['failed']}, hourly rows: {stats['hours']}, "
          f"daily rows: {stats['days']}")

def one_round(cities):
    log("\nStarting threaded cycle...")
    start = time.perf_counter()
    stats, live = run_cycle(cities)
    seconds = time.perf_counter() - start
    if live:
        show_live(live)
    show_stats(stats, seconds)
    return seconds

def monitor(cities, minutes, stop_event):
    """Background thread: repeat the cycle every `minutes` until stopped."""
    while not stop_event.wait(minutes * 60):  
        log(f"\n[Monitor] {time.strftime('%H:%M:%S')} - refreshing data")
        one_round(cities)

def ask_number(text, default):
    answer = input(text).strip()
    try:
        return float(answer) if answer else default
    except ValueError:
        return default

def main():
    raw = input("Enter city names separated by commas (e.g. Delhi, Mumbai, London): ")
    cities = []
    for name in raw.split(","):
        name = name.strip()
        if name and name.lower() not in [c.lower() for c in cities]:
            cities.append(name)
    if not cities:
        print("Error: please enter at least one city name.")
        return

    threaded_time = one_round(cities)

    if input("\nCompare with sequential (no threads) run? (y/n): ").strip().lower() == "y":
        log("Running without threads...")
        start = time.perf_counter()
        run_sequential(cities)
        sequential_time = time.perf_counter() - start
        print(f"\nSequential: {sequential_time:.2f} s   Threaded: {threaded_time:.2f} s   "
              f"Speed-up: {sequential_time / threaded_time:.1f}x")

    minutes = ask_number("\nAuto-refresh every how many minutes? (Enter = no refresh): ", 0)
    if minutes <= 0:
        return

    stop_event = threading.Event()
    thread = threading.Thread(target=monitor, args=(cities, minutes, stop_event),
                              name="Monitor", daemon=True)
    thread.start()
    print(f"Monitoring {len(cities)} cities every {minutes:g} min. Press Ctrl+C to stop.")
    try:
        while thread.is_alive():
            thread.join(timeout=0.5)   
    except KeyboardInterrupt:
        print("\nStopping monitor...")
        stop_event.set()
        thread.join()
        print("Stopped.")

if __name__ == "__main__":
    main()
