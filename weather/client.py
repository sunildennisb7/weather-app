"""Small client for the free Open-Meteo APIs (no API key needed)."""
import json
from dataclasses import dataclass
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings
from django.core.cache import cache

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather codes used by Open-Meteo, grouped into plain descriptions.
CONDITIONS = {
    0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"), 3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"), 48: ("Freezing fog", "🌫️"),
    51: ("Light drizzle", "🌦️"), 53: ("Drizzle", "🌦️"), 55: ("Heavy drizzle", "🌧️"),
    61: ("Light rain", "🌦️"), 63: ("Rain", "🌧️"), 65: ("Heavy rain", "🌧️"),
    66: ("Freezing rain", "🌧️"), 67: ("Freezing rain", "🌧️"),
    71: ("Light snow", "🌨️"), 73: ("Snow", "🌨️"), 75: ("Heavy snow", "❄️"), 77: ("Snow grains", "🌨️"),
    80: ("Rain showers", "🌦️"), 81: ("Rain showers", "🌧️"), 82: ("Violent showers", "⛈️"),
    85: ("Snow showers", "🌨️"), 86: ("Heavy snow showers", "❄️"),
    95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm with hail", "⛈️"), 99: ("Thunderstorm with hail", "⛈️"),
}


class WeatherError(Exception):
    pass


@dataclass
class Place:
    name: str
    country: str
    latitude: float
    longitude: float
    timezone: str

    @property
    def label(self):
        return f"{self.name}, {self.country}" if self.country else self.name


def describe(code):
    return CONDITIONS.get(code, ("Unknown", "🌡️"))


def _get_json(url, params):
    try:
        with urlopen(f"{url}?{urlencode(params)}", timeout=8) as response:
            return json.load(response)
    except (URLError, TimeoutError, ValueError) as exc:
        raise WeatherError("The weather service isn't answering right now. Please try again.") from exc


def find_places(query, count=5):
    data = _get_json(GEOCODE_URL, {"name": query, "count": count, "language": "en", "format": "json"})
    return [
        Place(r["name"], r.get("country", ""), r["latitude"], r["longitude"], r.get("timezone", "auto"))
        for r in data.get("results", [])
    ]


def forecast(place):
    key = f"forecast:{place.latitude:.3f}:{place.longitude:.3f}"
    cached = cache.get(key)
    if cached:
        return cached

    data = _get_json(FORECAST_URL, {
        "latitude": place.latitude,
        "longitude": place.longitude,
        "timezone": place.timezone or "auto",
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": 7,
    })
    current = data["current"]
    daily = data["daily"]
    result = {
        "place": place.label,
        "now": {
            "temp": round(current["temperature_2m"]),
            "feels_like": round(current["apparent_temperature"]),
            "humidity": current["relative_humidity_2m"],
            "wind": round(current["wind_speed_10m"]),
            "summary": describe(current["weather_code"])[0],
            "icon": describe(current["weather_code"])[1],
        },
        "days": [
            {
                "date": daily["time"][i],
                "high": round(daily["temperature_2m_max"][i]),
                "low": round(daily["temperature_2m_min"][i]),
                "rain_chance": daily["precipitation_probability_max"][i],
                "summary": describe(daily["weather_code"][i])[0],
                "icon": describe(daily["weather_code"][i])[1],
            }
            for i in range(len(daily["time"]))
        ],
    }
    cache.set(key, result, settings.WEATHER_CACHE_SECONDS)
    return result
