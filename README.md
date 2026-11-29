# TrendPredict

Fashion trend tracker. Collects posts from fashion communities, extracts items, colors, materials and aesthetics, scores what is gaining share week over week, builds outfit concepts around the strongest movers, and publishes a static dashboard (`index.html`).

## Pipeline

| Stage | Module | Output |
|---|---|---|
| Collect | `collect.py` | Reddit posts (12 subreddits, `new` + `top:month`) or any JSONL source |
| Extract | `extract.py`, `lexicon.py` | 66 items, 19 colors, 17 materials, 16 aesthetics, with aliases, plurals and longest-match |
| Store | `db.py` | SQLite via SQLAlchemy; 90-day retention |
| Score | `analyze.py` | Per-term share, growth vs baseline, engagement, status, 8-week series |
| Outfits | `outfits.py` | Hero piece plus supporting pieces, palette and fabrics drawn from co-mentions |
| Images | `images.py` | Optional OpenAI image generation, saved to `assets/outfits/` |
| Publish | `report.py`, `site.py` | `data/latest.json`, dated snapshots, `index.html` |

## Scoring

- **Share**: posts mentioning a term / posts in the window. Shares rather than raw counts, so a heavier collection day does not read as a trend.
- **Growth**: recent share (last 7 days) / baseline share (prior 28 days), both smoothed by 50 posts. Not reported until the baseline holds 100 posts.
- **Score**: `log(1 + mentions) x (1 + clamp(log2 growth, -1, 3)) x (1 + 0.1 x engagement)`, where engagement is the mean `log(1 + score + comments)`.

| Status | Rule |
|---|---|
| emerging | growth >= 2x and share < 3% |
| rising | growth >= 1.25x |
| declining | growth <= 0.8x |
| core | stable growth, share >= 5% |
| stable | everything else |
| tracking | baseline too small to compare |

Terms need at least 3 recent mentions to be listed.

## Setup

```bash
pip install -e ".[dev]"
cp .env.example .env   # fill in, then export the variables
```

| Variable | Required | Purpose |
|---|---|---|
| `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` | Yes in CI | App-only OAuth ("script" app at reddit.com/prefs/apps). Reddit blocks most unauthenticated requests from cloud IPs. |
| `REDDIT_USER_AGENT` | No | Descriptive user agent |
| `OPENAI_API_KEY` | For `--images` | Outfit images |
| `TRENDPREDICT_IMAGE_MODEL` | No | Default `gpt-image-1` |
| `TRENDPREDICT_SUBREDDITS` | No | Comma-separated override |
| `TRENDPREDICT_DB_URL` | No | Default `sqlite:///data/trendpredict.db` |

## Usage

```bash
trendpredict run                 # collect + analyze + build
trendpredict collect --subreddit streetwear --listing new --limit 100
trendpredict import posts.jsonl  # any source: {"id","source","title","body"?,"score"?,"num_comments"?,"created_at"}
trendpredict analyze --outfits 4 --images
trendpredict build
pytest -q
```

## Automation

- `.github/workflows/update.yml` runs daily at 06:17 UTC: collects posts, rescores, rebuilds `index.html` and commits the results. Images are generated on Mondays when `OPENAI_API_KEY` is set, or on a manual run with the `images` option. The post database carries between runs in the Actions cache.
- `.github/workflows/test.yml` runs the test suite on every push.

Add `REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET` and optionally `OPENAI_API_KEY` under Settings > Secrets and variables > Actions. GitHub Pages serving the repository root picks up each new `index.html`.

## Data

- `data/latest.json`: current snapshot (schema v2), what the site renders.
- `data/snapshots/trends_YYYYMMDD.json`: daily history.
- `data/legacy/`: the v1 export from January 2026. Its image URLs were temporary OpenAI links and no longer load; v2 saves images to the repository.

Built by Ibrahim Sheikh
