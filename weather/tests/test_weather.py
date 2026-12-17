from unittest import mock

from django.core.cache import cache
from django.test import TestCase

from weather import client
from weather.models import Search

SHEFFIELD = {"results": [{"name": "Sheffield", "country": "United Kingdom", "latitude": 53.38,
                          "longitude": -1.47, "timezone": "Europe/London"}]}
TWO_PLACES = {"results": [
    {"name": "Paris", "country": "France", "latitude": 48.85, "longitude": 2.35, "timezone": "Europe/Paris"},
    {"name": "Paris", "country": "United States", "latitude": 33.66, "longitude": -95.56, "timezone": "America/Chicago"},
]}
FORECAST = {
    "current": {"temperature_2m": 7.6, "apparent_temperature": 4.2, "relative_humidity_2m": 81,
                "wind_speed_10m": 18.4, "weather_code": 61},
    "daily": {"time": ["2026-12-17", "2026-12-18"], "weather_code": [61, 3],
              "temperature_2m_max": [8.1, 6.4], "temperature_2m_min": [2.2, 1.0],
              "precipitation_probability_max": [70, 20]},
}


def fake_api(geocode):
    def respond(url, params):
        return geocode if url == client.GEOCODE_URL else FORECAST
    return respond


class WeatherPageTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_search_shows_current_weather_and_week(self):
        with mock.patch.object(client, "_get_json", side_effect=fake_api(SHEFFIELD)):
            r = self.client.get("/", {"q": "Sheffield"})
        self.assertContains(r, "Sheffield, United Kingdom")
        self.assertContains(r, "8°C")
        self.assertContains(r, "Light rain")
        self.assertContains(r, "Thu 17 Dec")
        self.assertContains(r, "70%")

    def test_ambiguous_name_asks_which_place(self):
        with mock.patch.object(client, "_get_json", side_effect=fake_api(TWO_PLACES)):
            r = self.client.get("/", {"q": "Paris"})
        self.assertContains(r, "Which one did you mean?")
        self.assertContains(r, "Paris, United States")

    def test_unknown_place(self):
        with mock.patch.object(client, "_get_json", side_effect=fake_api({})):
            r = self.client.get("/", {"q": "Nowhereville"})
        self.assertContains(r, "Couldn&#x27;t find a place")

    def test_service_down_shows_friendly_error(self):
        with mock.patch.object(client, "_get_json", side_effect=client.WeatherError("The weather service isn't answering")):
            r = self.client.get("/", {"q": "Sheffield"})
        self.assertContains(r, "isn&#x27;t answering")

    def test_recent_searches_are_saved_and_counted(self):
        with mock.patch.object(client, "_get_json", side_effect=fake_api(SHEFFIELD)):
            self.client.get("/", {"q": "Sheffield"})
            cache.clear()
            self.client.get("/", {"q": "sheffield"})
        search = Search.objects.get()
        self.assertEqual(search.count, 2)
        self.assertContains(self.client.get("/"), "Sheffield, United Kingdom")

    def test_forecast_is_cached(self):
        place = client.Place("Sheffield", "UK", 53.38, -1.47, "Europe/London")
        with mock.patch.object(client, "_get_json", return_value=FORECAST) as api:
            client.forecast(place)
            client.forecast(place)
        self.assertEqual(api.call_count, 1)

    def test_unknown_weather_code(self):
        self.assertEqual(client.describe(1234)[0], "Unknown")
