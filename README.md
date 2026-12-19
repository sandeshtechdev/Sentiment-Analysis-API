# Sentiment Analysis API (v2, scalable)

Flask REST API for sentiment analysis. **VADER (NLTK)** by default, optional **Hugging Face DistilBERT**.
Supports English + basic **Roman Urdu** (e.g. "ye acha nahi hai" -> negative).

## What is new in v2
| Feature | Why it helps scaling |
|---|---|
| App factory + blueprint, versioned routes `/api/v1/...` | clean structure, easy to extend |
| Env-based config (`config.py`) | same code in dev / Docker / cloud |
| LRU cache | repeated texts answered instantly, less CPU |
| Rate limiter + optional `X-API-Key` | protects the server from abuse |
| Batch + CSV upload endpoints | process thousands of rows in one call |
| Gunicorn (multi-worker, threads, preload) | uses all CPU cores |
| Docker (non-root, healthcheck) + docker-compose | one-command deploy |
| `/api/v1/stats`, request IDs, access logs | monitoring / debugging |
| GitHub Actions CI + 10 tests | safe changes |
| Roman Urdu lexicon (`roman_urdu.py`) | better accuracy for Pakistani chat text |

## Run (local)
Mac/Linux `./run.sh` | Windows `run.bat` -> http://localhost:5001  (port 5001 because macOS uses 5000)

## Production-style
```
gunicorn -c gunicorn.conf.py wsgi:app        # PORT, WEB_CONCURRENCY, THREADS env vars
docker compose up --build                    # http://localhost:5000
```

## Endpoints
| Method | Path | Body |
|---|---|---|
| GET | `/api/v1/health` | |
| GET | `/api/v1/models` | |
| GET | `/api/v1/stats` | |
| POST | `/api/v1/predict` | `{"text": "...", "model": "vader"}` |
| POST | `/api/v1/predict/batch` | `{"texts": ["a","b"]}` |
| POST | `/api/v1/predict/csv` | form: `file=@data.csv`, `column=text` |

```
curl -X POST localhost:5001/api/v1/predict -H "Content-Type: application/json" -d '{"text":"ye acha nahi hai"}'
curl -X POST localhost:5001/api/v1/predict/csv -F file=@data.csv -F column=text
```

## Settings (environment variables)
`API_KEY` (enable auth), `RATE_LIMIT`/`RATE_WINDOW`, `CACHE_SIZE`, `MAX_BATCH`, `MAX_CSV_ROWS`,
`MAX_TEXT_LEN`, `DEFAULT_MODEL`, `TRUST_PROXY=1` (behind Nginx/Render), `WEB_CONCURRENCY`.

## Transformer model
`pip install -r requirements-transformer.txt` (internet needed once). Without it the API falls back to VADER and adds a `note`.

## Scaling further
Cache and rate limiter are per-process. For several servers, replace them with Redis (same `get/set` and `hit` interfaces).
For heavy transformer traffic, run it as a separate service (or use a GPU) and keep VADER for fast requests.

## Deploy on Render
1. Push this repo to GitHub.
2. Render dashboard -> **New +** -> **Blueprint** -> pick the repo (`render.yaml` is auto-detected).
3. Click **Apply**; Render installs deps, downloads the VADER lexicon, and starts Gunicorn.
4. Your API is live at `https://<service>.onrender.com/api/v1/health`.
   Add `API_KEY` in the Render dashboard (Environment) to require the `X-API-Key` header.

## Tests
`pytest`
