# TrendPredict

Fashion signal tracker. The page is a quiet clothes rail: six categories on a circular rack, and a search field under it. Search reads `data/latest_signals.json`, which the Python pipeline fills from public sources.

The report does not include a prediction accuracy. Hemlines, lipstick, the underwear index, a fixed 20-year cycle, and Pantone's Color of the Year are recorded as signals the pipeline refuses to use.

## Run

```bash
python -m trendpredict
python -m http.server 8000
```

Open `http://127.0.0.1:8000/`. Drag the rail, or use the arrow keys. Search looks through the categories and the signal report. A `file://` URL cannot load that report, and the search note says so.

`python -m trendpredict --offline` writes the sample fixtures and does not touch the network. That path is what the tests use.

```bash
python -m pytest
```

Runtime dependencies are the Python standard library. `requirements.txt` is pytest only.

## Sources

Live, no key:

- Wikimedia Commons file titles for runway and street-style images
- Mastodon public tag timelines, plus Reddit public JSON when the host allows it
- Fashion RSS from The Guardian, Vogue, WWD, and Hypebeast
- Yahoo Finance charts for apparel, luxury, textile, and retail symbols, and ICE cotton futures (`CT=F`)
- Open-Meteo temperatures for New York
- World Bank freshwater per person and manufacturing share for a short list of apparel and fiber countries

Optional keys, read from the environment and never written into the repo:

- `FRED_API_KEY` for the IMF global cotton price, FRED series `PCOTTINDUSDM`
- `NASS_API_KEY` for USDA Quick Stats cotton, wool, and hemp production

If a feed is blocked or a key is unset, that signal falls back to `data/samples/` and is marked `sample`.

## What was wrong before

The first commit described a Python, SQLAlchemy, and DALL-E system that was not in the repository. The page hardcoded three outfits and pointed their images at expired signed URLs, so the pictures never loaded. Those signatures are removed from `trend_collection_20260106_131326.json`. The toolbar buttons did nothing. The volume claim ("1,500+ articles") was not backed by anything in the repo.

Built by Ibrahim Sheikh.
