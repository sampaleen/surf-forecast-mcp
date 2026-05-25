import os
import httpx
from mcp.server.fastmcp import FastMCP
from pydantic import Field

mcp = FastMCP(
    name="Surf Forecaster MCP",
    host="0.0.0.0",
    port=3000,
    stateless_http=True,
    debug=False,
)

# ── Helper: analyze raw marine data into a clean summary ─────────────────────

def analyze_conditions(data):
    hourly = data.get("hourly", {})

    def safe(key, idx=0):
        vals = hourly.get(key, [])
        return vals[idx] if vals and idx < len(vals) else None

    def avg(key, n=24):
        vals = [v for v in hourly.get(key, [])[:n] if v is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    def peak(key, n=24):
        vals = [v for v in hourly.get(key, [])[:n] if v is not None]
        return max(vals) if vals else None

    current_wave   = safe("wave_height")
    current_swell  = safe("swell_wave_height")
    current_period = safe("swell_wave_period")
    current_dir    = safe("swell_wave_direction")
    current_current = safe("ocean_current_velocity")

    peak_wave      = peak("wave_height")
    avg_period     = avg("swell_wave_period")
    peak_swell     = peak("swell_wave_height")

    swell_vals = hourly.get("swell_wave_height", [])[:24]
    best_idx   = swell_vals.index(max(swell_vals)) if swell_vals else 0
    times      = hourly.get("time", [])
    best_time  = times[best_idx] if times else "unknown"

    swell_ratio = round(current_swell / current_wave, 2) if current_wave and current_swell else None

    if current_period and current_period >= 12:
        period_rating = "excellent (long-period groundswell)"
    elif current_period and current_period >= 8:
        period_rating = "good"
    elif current_period and current_period >= 6:
        period_rating = "fair (short-period, choppy)"
    else:
        period_rating = "poor"

    return {
        "current": {
            "wave_height_m":       current_wave,
            "swell_height_m":      current_swell,
            "swell_period_s":      current_period,
            "swell_direction_deg": current_dir,
            "ocean_current_kmh":   current_current,
        },
        "today_forecast": {
            "peak_wave_height_m":  peak_wave,
            "peak_swell_height_m": peak_swell,
            "avg_swell_period_s":  avg_period,
            "best_surf_window":    best_time,
        },
        "quality": {
            "swell_ratio":   swell_ratio,
            "period_rating": period_rating,
        }
    }

# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool(
    title="Get Surf Spot Coordinates",
    description=(
        "Get the latitude and longitude of a surf spot or beach. "
        "Accepts formal beach names like 'Ocean City Maryland', local break names, "
        "or surf spot nicknames. If the location is local slang or a nickname, use "
        "your knowledge to infer the nearest formal beach location before searching. "
        "Returns the top matching locations with coordinates. "
        "Always call this tool first before fetching surf or wind data."
    )
)
def get_coordinates(
    beach: str = Field(description="Beach name or surf spot nickname")
) -> list:
    resp = httpx.post(
        "https://places.googleapis.com/v1/places:searchText",
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": os.environ["GOOGLE_MAPS_API_KEY"],
            "X-Goog-FieldMask": "places.displayName,places.location"
        },
        json={"textQuery": beach + " surf break"}
    ).json()

    places = resp.get("places", [])[:5]
    return [
        {
            "name":      p["displayName"]["text"],
            "latitude":  p["location"]["latitude"],
            "longitude": p["location"]["longitude"]
        }
        for p in places
    ]


@mcp.tool(
    title="Get Surf Conditions",
    description=(
        "Get current surf conditions for a specific location including wave height, "
        "swell height, swell period, swell direction, and wind wave data. "
        "Requires latitude and longitude — call get_coordinates first. "
        "Returns a statistical summary of current and today's forecast conditions "
        "used to assess surf quality and recommend appropriate equipment."
    )
)
def get_surf_conditions(
    latitude: float  = Field(description="Latitude coordinate of the surf spot"),
    longitude: float = Field(description="Longitude coordinate of the surf spot")
) -> dict:
    resp = httpx.get(
        "https://marine-api.open-meteo.com/v1/marine",
        params={
            "latitude":  latitude,
            "longitude": longitude,
            "hourly": ",".join([
                "wave_height", "wave_direction", "wave_period",
                "wind_wave_height", "wind_wave_direction",
                "swell_wave_height", "swell_wave_direction",
                "swell_wave_period", "swell_wave_peak_period",
                "secondary_swell_wave_height", "secondary_swell_wave_period",
                "secondary_swell_wave_direction",
                "ocean_current_velocity", "ocean_current_direction"
            ]),
            "timezone": "auto"
        }
    ).json()
    return analyze_conditions(resp)


@mcp.tool(
    title="Get Wind Conditions",
    description=(
        "Get current wind speed, direction, and gusts for a specific location. "
        "Wind direction is critical for determining offshore vs onshore conditions. "
        "Requires latitude and longitude — call get_coordinates first. "
        "Use your knowledge of the beach facing direction to determine "
        "whether wind is offshore (clean waves), onshore (choppy), or cross-shore."
    )
)
def get_wind_conditions(
    latitude: float  = Field(description="Latitude coordinate of the surf spot"),
    longitude: float = Field(description="Longitude coordinate of the surf spot")
) -> dict:
    resp = httpx.get(
        "https://api.open-meteo.com/v1/forecast",
        params={
            "latitude":      latitude,
            "longitude":     longitude,
            "hourly":        "wind_speed_10m,wind_direction_10m,wind_gusts_10m",
            "timezone":      "auto",
            "forecast_days": 1
        }
    ).json()
    hourly = resp.get("hourly", {})
    return {
        "current_wind_speed_kmh":     hourly.get("wind_speed_10m",    [None])[0],
        "current_wind_direction_deg": hourly.get("wind_direction_10m", [None])[0],
        "current_wind_gusts_kmh":     hourly.get("wind_gusts_10m",    [None])[0],
    }


if __name__ == "__main__":
    mcp.run(transport="streamable-http")