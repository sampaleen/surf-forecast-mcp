# 🌊 Surf Forecast MCP

An MCP server that gives Claude real-time surf forecasting superpowers. Ask Claude about any surf spot in the world and get live wave conditions, wind quality, and board recommendations.

## What it does

Connect this to Claude and ask things like:

- *"How are the waves at Pipeline today?"*
- *"Is it worth paddling out at Assateague this morning?"*
- *"What board should I bring to Trestles?"*
- *"Best time to surf Malibu today?"*

Claude will fetch live data, analyze conditions, and respond like an expert surf forecaster.

## Tools

- **get_coordinates** — converts any beach name, break name, or local nickname to coordinates using Google Places
- **get_surf_conditions** — fetches live wave height, swell height, period, direction, and current data
- **get_wind_conditions** — fetches wind speed, direction, and gusts to determine offshore vs onshore conditions

## Data sources

- [Open-Meteo Marine API](https://open-meteo.com/en/docs/marine-weather-api) — free, no key required
- [Google Places API](https://developers.google.com/maps/documentation/places/web-service) — finds surf spots by name

## Setup

**Requirements:** Python 3.11+, [uv](https://docs.astral.sh/uv/)

```bash
git clone https://github.com/yourusername/surf-forecast-mcp
cd surf-forecast-mcp
uv install
```

Set your Google Maps API key:

```bash
export GOOGLE_MAPS_API_KEY="your-key-here"
```

Run locally:

```bash
uv run python main.py
```

## Deployment

This server is deployed via [Alpic](https://alpic.io) and connects directly to Claude.ai as a custom connector.

To deploy your own:
1. Push to GitHub
2. Import repo in Alpic and deploy
3. Add `GOOGLE_MAPS_API_KEY` as an environment variable in Alpic settings
4. Copy the Alpic deployment URL
5. Add it as a custom connector in Claude.ai under Settings → Connectors

## Built with

- [FastMCP](https://github.com/jlowin/fastmcp) — MCP server framework
- [Open-Meteo](https://open-meteo.com) — free marine and weather API
- [Google Places API](https://developers.google.com/maps/documentation/places/web-service) — surf spot geocoding
- [httpx](https://www.python-httpx.org) — HTTP client
- [Alpic](https://alpic.io) — MCP server deployment
