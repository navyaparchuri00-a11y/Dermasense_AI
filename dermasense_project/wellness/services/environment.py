"""Environmental UV, weather, and humidity service (clearly separate from AI)."""

import json
from urllib.parse import urlencode
from urllib.request import urlopen

from django.core.cache import cache


def build_environmental_skincare_alerts(
    uv_index: float | None, humidity: float | None, temperature_c: float | None
) -> list[str]:
    """Generate general environmental skincare alerts from weather/UV readings."""
    alerts: list[str] = []
    if uv_index is not None:
        if uv_index >= 6.0:
            alerts.append(
                f"High UV Alert (UV {uv_index}): Apply broad-spectrum SPF 30+ sunscreen, wear protective clothing, and limit direct sun between 10 AM and 4 PM."
            )
        elif uv_index >= 3.0:
            alerts.append(
                f"Moderate UV (UV {uv_index}): Daily sunscreen and shade are advised for prolonged outdoor time."
            )
        else:
            alerts.append(
                f"Low UV (UV {uv_index}): Basic sun protection is sufficient for brief outdoor activity."
            )

    if humidity is not None:
        if humidity < 35:
            alerts.append(
                f"Low Humidity ({humidity}%): Dry air can weaken the skin barrier—apply a gentle fragrance-free moisturizer after washing."
            )
        elif humidity > 75:
            alerts.append(
                f"High Humidity ({humidity}%): Sweat and moisture can irritate skin folds—wear breathable cotton fabrics and keep skin dry."
            )

    if temperature_c is not None and temperature_c >= 35.0:
        alerts.append(
            f"Hot Weather ({temperature_c}°C): Stay hydrated and cleanse sweat gently to avoid clogged pores or heat irritation."
        )

    return alerts


def build_daily_skin_tip(
    uv_index: float | None, humidity: float | None, temperature_c: float | None
) -> dict:
    """Build a structured AM/PM daily skincare tip from live UV, humidity, and temperature."""
    uv_val = float(uv_index) if uv_index is not None else 0.0
    hum_val = float(humidity) if humidity is not None else 50.0
    temp_val = float(temperature_c) if temperature_c is not None else 26.0

    if uv_val >= 8.0:
        uv_level, uv_tone = "Very High UV", "danger"
        spf_advice = "SPF 50+ PA++++ broad-spectrum; reapply every 2 hours outdoors"
        headline = "High-Protection Sun Shield Day"
    elif uv_val >= 6.0:
        uv_level, uv_tone = "High UV", "danger"
        spf_advice = "SPF 50 PA+++ broad-spectrum before stepping out; reapply at midday"
        headline = "UV Defense & Antioxidant Day"
    elif uv_val >= 3.0:
        uv_level, uv_tone = "Moderate UV", "warn"
        spf_advice = "SPF 30–50 broad-spectrum in the morning; seek shade at peak noon"
        headline = "Balanced Daily Sun Care"
    else:
        uv_level, uv_tone = "Low UV", "ok"
        spf_advice = "SPF 30+ daily moisturizer is enough for brief outdoor exposure"
        headline = "Gentle Barrier & Repair Day"

    if hum_val > 75:
        hydration_advice = "Oil-free / gel moisturizer + lightweight matte sunscreen"
        am_tip = "Use a gentle foaming or salicylic cleanser, lightweight niacinamide serum, and non-comedogenic gel SPF so sweat doesn't clog pores."
        pm_tip = "Double-cleanse sweat/sunscreen gently at night and apply a light hydrating gel-cream."
    elif hum_val < 35:
        hydration_advice = "Ceramide + Hyaluronic Acid barrier cream"
        am_tip = "Skip harsh foaming washes; apply hyaluronic acid on damp skin, seal with a ceramide moisturizer, then layer hydrating SPF."
        pm_tip = "Focus on barrier recovery—use a creamy cleanser and richer ceramide/squalane moisturizer overnight."
    else:
        hydration_advice = "Balanced lotion or gel-cream moisturizer"
        am_tip = "Cleanse gently, apply an antioxidant (Vitamin C or Niacinamide) for daytime defense, and finish with broad-spectrum sunscreen."
        pm_tip = "Wash off the day's sunscreen and pollution with a mild cleanser, then apply your targeted night serum or soothing moisturizer."

    if temp_val >= 34.0:
        am_tip += " Carry a soft tissue or mist to dab sweat instead of rubbing skin."
    elif uv_val >= 6.0:
        pm_tip += " Add soothing panthenol or aloe if you spent time in direct sun."

    return {
        "uv_level": uv_level,
        "uv_tone": uv_tone,
        "headline": headline,
        "spf_advice": spf_advice,
        "hydration_advice": hydration_advice,
        "am_tip": am_tip,
        "pm_tip": pm_tip,
    }


def _fetch_open_meteo(lat: float, lon: float, label: str, cache_key: str, timeout_sec: float) -> dict:
    weather_qs = urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,uv_index",
            "timezone": "auto",
        }
    )
    with urlopen(f"https://api.open-meteo.com/v1/forecast?{weather_qs}", timeout=timeout_sec) as w_resp:
        w_data = json.loads(w_resp.read().decode("utf-8"))

    current = w_data.get("current") or {}
    temp = current.get("temperature_2m")
    humidity = current.get("relative_humidity_2m")
    uv = current.get("uv_index")
    alerts = build_environmental_skincare_alerts(uv, humidity, temp)
    daily_tip = build_daily_skin_tip(uv, humidity, temp)

    res = {
        "available": True,
        "city": label,
        "temperature_c": temp,
        "humidity": humidity,
        "uv_index": uv,
        "alerts": alerts,
        "daily_tip": daily_tip,
        "error": "",
    }
    cache.set(cache_key, res, 900)
    return res


def fetch_environment_for_city(city: str, timeout_sec: float = 1.5) -> dict:
    """Look up live weather, humidity, and UV index via Open-Meteo (cached 15 min)."""
    city_clean = (city or "").strip()
    if not city_clean:
        return {"available": False, "city": "", "error": "Enter a city to check local UV & weather."}

    cache_key = f"env_weather_v2_{city_clean.lower()}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    try:
        geo_qs = urlencode({"name": city_clean, "count": 1, "language": "en", "format": "json"})
        with urlopen(f"https://geocoding-api.open-meteo.com/v1/search?{geo_qs}", timeout=timeout_sec) as resp:
            geo_data = json.loads(resp.read().decode("utf-8"))

        results = geo_data.get("results") or []
        if not results:
            res = {"available": False, "city": city_clean, "error": f"City '{city_clean}' not found."}
            cache.set(cache_key, res, 300)
            return res

        loc = results[0]
        label = f"{loc.get('name', city_clean)}, {loc.get('country', '')}".strip(", ")
        return _fetch_open_meteo(loc["latitude"], loc["longitude"], label, cache_key, timeout_sec)
    except Exception:
        res = {
            "available": False,
            "city": city_clean,
            "error": "Live weather/UV service is temporarily unreachable (offline or blocked).",
        }
        cache.set(cache_key, res, 120)
        return res


def fetch_environment_for_coords(lat: float, lon: float, timeout_sec: float = 1.5) -> dict:
    """Look up live weather, humidity, and UV index using GPS coordinates (cached 15 min)."""
    cache_key = f"env_coords_v2_{round(lat, 2)}_{round(lon, 2)}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached
    try:
        label = f"Your Location ({lat:.2f}, {lon:.2f})"
        return _fetch_open_meteo(lat, lon, label, cache_key, timeout_sec)
    except Exception:
        res = {
            "available": False,
            "city": "Your Location",
            "error": "Live weather/UV service is temporarily unreachable (offline or blocked).",
        }
        cache.set(cache_key, res, 120)
        return res