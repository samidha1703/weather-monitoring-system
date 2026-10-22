
import requests


def get_city_coordinates(city):
    url = "https://geocoding-api.open-meteo.com/v1/search"

    params = {
        "name": city,
        "count": 1,
        "language": "en",
        "format": "json"
    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()

    if not data.get("results"):
        raise ValueError("City not found: " + city)

    latitude = data["results"][0]["latitude"]
    longitude = data["results"][0]["longitude"]

    return latitude, longitude


def get_condition(code):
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


def fetch_weather(city):
    latitude, longitude = get_city_coordinates(city)

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,"
            "apparent_temperature,is_day,precipitation,rain,"
            "showers,snowfall,weather_code,cloud_cover,"
            "pressure_msl,surface_pressure,wind_speed_10m,"
            "wind_direction_10m,wind_gusts_10m,uv_index"
        ),
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,precipitation_sum,"
            "rain_sum,wind_speed_10m_max,uv_index_max,"
            "sunrise,sunset,daylight_duration"
        ),
        "forecast_days": 1,
        "timezone": "auto"
    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()
    current = data["current"]
    daily = data["daily"]

    return {
        "city": city,
        "temperature": current["temperature_2m"],
        "feels_like": current["apparent_temperature"],
        "humidity": current["relative_humidity_2m"],
        "wind_speed": current["wind_speed_10m"],
        "wind_direction": current["wind_direction_10m"],
        "wind_gusts": current["wind_gusts_10m"],
        "condition": get_condition(current["weather_code"]),
        "is_day": current["is_day"],
        "precipitation": current["precipitation"],
        "rain": current["rain"],
        "showers": current["showers"],
        "snowfall": current["snowfall"],
        "cloud_cover": current["cloud_cover"],
        "pressure_msl": current["pressure_msl"],
        "surface_pressure": current["surface_pressure"],
        "uv_index": current["uv_index"],
        "date_time": current["time"],
        "max_temp": daily["temperature_2m_max"][0],
        "min_temp": daily["temperature_2m_min"][0],
        "rain_probability": daily["precipitation_probability_max"][0],
        "precipitation_sum": daily["precipitation_sum"][0],
        "rain_sum": daily["rain_sum"][0],
        "max_wind": daily["wind_speed_10m_max"][0],
        "uv_max": daily["uv_index_max"][0],
        "sunrise": daily["sunrise"][0],
        "sunset": daily["sunset"][0],
        "daylight_duration": daily["daylight_duration"][0]
    }


def fetch_forecast(city):
    latitude, longitude = get_city_coordinates(city)

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": (
            "temperature_2m_max,temperature_2m_min,"
            "precipitation_probability_max,precipitation_sum,"
            "rain_sum,wind_speed_10m_max,uv_index_max,"
            "sunrise,sunset,daylight_duration"
        ),
        "forecast_days": 7,
        "timezone": "auto"
    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()

    return data["daily"]


if __name__ == "__main__":
    city = input("Enter city name: ")

    try:
        weather = fetch_weather(city)

        print("\nLIVE WEATHER")
        print("City:", weather["city"])
        print("Temperature:", weather["temperature"], "°C")
        print("Feels Like:", weather["feels_like"], "°C")
        print("Humidity:", weather["humidity"], "%")
        print("Wind Speed:", weather["wind_speed"], "km/h")
        print("Wind Direction:", weather["wind_direction"], "degrees")
        print("Wind Gusts:", weather["wind_gusts"], "km/h")
        print("Condition:", weather["condition"])
        print("Daytime:", "Yes" if weather["is_day"] else "No")
        print("Precipitation:", weather["precipitation"], "mm")
        print("Rain:", weather["rain"], "mm")
        print("Showers:", weather["showers"], "mm")
        print("Snowfall:", weather["snowfall"], "cm")
        print("Cloud Cover:", weather["cloud_cover"], "%")
        print("Sea-Level Pressure:", weather["pressure_msl"], "hPa")
        print("Surface Pressure:", weather["surface_pressure"], "hPa")
        print("UV Index:", weather["uv_index"])
        print("Today's Maximum:", weather["max_temp"], "°C")
        print("Today's Minimum:", weather["min_temp"], "°C")
        print("Rain Probability:", weather["rain_probability"], "%")
        print("Total Precipitation:", weather["precipitation_sum"], "mm")
        print("Total Rain:", weather["rain_sum"], "mm")
        print("Maximum Wind Today:", weather["max_wind"], "km/h")
        print("Maximum UV Index:", weather["uv_max"])
        print("Sunrise:", weather["sunrise"])
        print("Sunset:", weather["sunset"])
        print(
            "Daylight Duration:",
            round(weather["daylight_duration"] / 3600, 2),
            "hours"
        )
        print("Time:", weather["date_time"])

        forecast = fetch_forecast(city)

        print("\n7-DAY FORECAST")

        for i in range(len(forecast["time"])):
            print("\nDate:", forecast["time"][i])
            print("Maximum:", forecast["temperature_2m_max"][i], "°C")
            print("Minimum:", forecast["temperature_2m_min"][i], "°C")
            print(
                "Precipitation probability:",
                forecast["precipitation_probability_max"][i], "%"
            )
            print(
                "Total precipitation:",
                forecast["precipitation_sum"][i], "mm"
            )
            print("Total rain:", forecast["rain_sum"][i], "mm")
            print(
                "Maximum wind speed:",
                forecast["wind_speed_10m_max"][i], "km/h"
            )
            print("Maximum UV index:", forecast["uv_index_max"][i])
            print("Sunrise:", forecast["sunrise"][i])
            print("Sunset:", forecast["sunset"][i])
            print(
                "Daylight duration:",
                round(forecast["daylight_duration"][i] / 3600, 2),
                "hours"
            )

    except Exception as error:
        print("Error:", error)
        print("Hieeee")
