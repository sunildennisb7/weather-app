from datetime import date

from django.db.models import F
from django.shortcuts import render

from . import client
from .models import Search


def home(request):
    query = request.GET.get("q", "").strip()
    context = {"query": query, "recent": Search.objects.all()[:6]}

    lat, lon = request.GET.get("lat"), request.GET.get("lon")
    try:
        if lat and lon:
            place = client.Place(request.GET.get("name", "Selected place"), "", float(lat), float(lon),
                                 request.GET.get("tz", "auto"))
            context["weather"] = load(place)
        elif query:
            places = client.find_places(query)
            if not places:
                context["error"] = f"Couldn't find a place called “{query}”."
            elif len(places) == 1:
                context["weather"] = load(places[0])
            else:
                context["choices"] = places
    except client.WeatherError as exc:
        context["error"] = str(exc)
    except ValueError:
        context["error"] = "That location doesn't look right."

    if "weather" in context:
        for day in context["weather"]["days"]:
            day["weekday"] = date.fromisoformat(day["date"]).strftime("%a %d %b")
    return render(request, "weather/home.html", context)


def load(place):
    result = client.forecast(place)
    search, created = Search.objects.get_or_create(
        latitude=round(place.latitude, 4),
        longitude=round(place.longitude, 4),
        defaults={"label": place.label, "timezone": place.timezone},
    )
    if not created:
        Search.objects.filter(pk=search.pk).update(count=F("count") + 1, label=place.label)
    return result
