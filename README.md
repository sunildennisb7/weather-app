# Weather (Django)

Type a city and see the weather there now and for the next seven days:
temperature, "feels like", humidity, wind and the chance of rain.

I designed and first built this app with Django in May 2019.

_Rebuilt in 2026 with AI-assisted coding from my original May 2019 project (original code lost)._

## Features

- City search, with a "Which one did you mean?" list when a name matches
  several places (Paris, France or Paris, Texas)
- Current conditions and a 7-day forecast with icons
- Recent searches saved as one-tap shortcuts, with a count per place
- Forecasts cached for 10 minutes, so repeated searches don't call the API again
- A friendly message when the weather service is down

Weather data comes from [Open-Meteo](https://open-meteo.com/), which is free
and needs no API key.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
# open http://localhost:8000
```

## How it works

```
weather/client.py   Open-Meteo calls: find_places() and forecast(), with caching
weather/views.py    The search page: one match, several matches or none
weather/models.py   Search: recent places, one row per location
```

Open-Meteo returns weather as WMO weather codes (for example `61` is light
rain). `client.CONDITIONS` turns them into words and icons.

## Tests

```bash
python manage.py test
```

7 tests cover search results, ambiguous names, unknown places, API failures,
saved searches and caching. The API is mocked, so the tests run offline.

## Licence

MIT
