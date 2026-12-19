import csv
import io
import time

from flask import Blueprint, current_app, g, jsonify, render_template, request

bp = Blueprint("api", __name__)
LABELS = ("positive", "neutral", "negative")


def _bad(msg, code=400):
    return jsonify({"error": msg}), code


@bp.before_request
def guard():
    """API-key check (if configured) + rate limit for every /api/v1 endpoint except health."""
    if not request.path.startswith("/api/v1") or request.path == "/api/v1/health":
        return None
    key = request.headers.get("X-API-Key")
    required = current_app.config["API_KEY"]
    if required and key != required:
        return _bad("missing or invalid X-API-Key", 401)
    ok, remaining, retry = current_app.extensions["limiter"].hit(key or request.remote_addr)
    g.remaining = remaining
    if not ok:
        resp = jsonify({"error": "rate limit exceeded", "retry_after": retry})
        resp.status_code, resp.headers["Retry-After"] = 429, str(retry)
        return resp
    current_app.extensions["stats"]["requests"] += 1
    return None


@bp.after_request
def add_headers(resp):
    if hasattr(g, "remaining"):
        resp.headers["X-RateLimit-Remaining"] = str(g.remaining)
    return resp


def _run(texts, model):
    svc, stats = current_app.extensions["service"], current_app.extensions["stats"]
    results = []
    for t in texts:
        r = svc.analyze(t, model)
        stats["predictions"] += 1
        stats["labels"][r["label"] if r["label"] in LABELS else "neutral"] += 1
        results.append({"text": t, **r})
    return results


def _model(data):
    m = data.get("model", current_app.config["DEFAULT_MODEL"])
    return m if m in ("vader", "transformer") else None


@bp.get("/")
def home():
    return render_template("index.html", key_required=bool(current_app.config["API_KEY"]))


@bp.get("/api/v1/health")
def health():
    return jsonify({"status": "ok"})


@bp.get("/api/v1/models")
def models():
    return jsonify({"default": current_app.config["DEFAULT_MODEL"],
                    "models": current_app.extensions["service"].models()})


@bp.get("/api/v1/stats")
def stats():
    s = current_app.extensions["stats"]
    return jsonify({**s, "uptime_seconds": int(time.time() - s["started"]),
                    "cache": current_app.extensions["service"].cache.stats()})


@bp.post("/api/v1/predict")
def predict():
    data = request.get_json(silent=True) or {}
    text, model = data.get("text"), _model(data)
    if not isinstance(text, str) or not text.strip():
        return _bad("'text' is required and must be a non-empty string")
    if len(text) > current_app.config["MAX_TEXT_LEN"]:
        return _bad(f"text too long (max {current_app.config['MAX_TEXT_LEN']} characters)")
    if model is None:
        return _bad("model must be 'vader' or 'transformer'")
    return jsonify(_run([text], model)[0])


@bp.post("/api/v1/predict/batch")
def predict_batch():
    data = request.get_json(silent=True) or {}
    texts, model = data.get("texts"), _model(data)
    if not isinstance(texts, list) or not texts or not all(isinstance(t, str) and t.strip() for t in texts):
        return _bad("'texts' must be a non-empty list of non-empty strings")
    if len(texts) > current_app.config["MAX_BATCH"]:
        return _bad(f"too many texts (max {current_app.config['MAX_BATCH']})")
    if any(len(t) > current_app.config["MAX_TEXT_LEN"] for t in texts):
        return _bad("one of the texts is too long")
    if model is None:
        return _bad("model must be 'vader' or 'transformer'")
    results = _run(texts, model)
    summary = {l: sum(r["label"] == l for r in results) for l in LABELS}
    return jsonify({"count": len(results), "summary": summary, "results": results})


@bp.post("/api/v1/predict/csv")
def predict_csv():
    """multipart form: file=<csv>, column=<name, default 'text'>, model=<optional>"""
    f = request.files.get("file")
    if f is None:
        return _bad("upload a CSV as form field 'file'")
    column, model = request.form.get("column", "text"), _model(request.form)
    if model is None:
        return _bad("model must be 'vader' or 'transformer'")
    reader = csv.DictReader(io.StringIO(f.read().decode("utf-8-sig", errors="ignore")))
    if column not in (reader.fieldnames or []):
        return _bad(f"column '{column}' not found; available: {reader.fieldnames}")
    texts = []
    for row in reader:
        t = (row.get(column) or "").strip()
        if t:
            texts.append(t[: current_app.config["MAX_TEXT_LEN"]])
        if len(texts) >= current_app.config["MAX_CSV_ROWS"]:
            break
    if not texts:
        return _bad("no non-empty rows found")
    results = _run(texts, model)
    summary = {l: sum(r["label"] == l for r in results) for l in LABELS}
    return jsonify({"count": len(results), "summary": summary, "results": results})
