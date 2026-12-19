import logging
import time
import uuid

from flask import Flask, g, jsonify, request
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .engines import SentimentService
from .ratelimit import RateLimiter


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    app.extensions["service"] = SentimentService(app.config["CACHE_SIZE"])
    app.extensions["limiter"] = RateLimiter(app.config["RATE_LIMIT"], app.config["RATE_WINDOW"])
    app.extensions["stats"] = {"requests": 0, "predictions": 0, "labels": {"positive": 0, "neutral": 0, "negative": 0},
                               "started": time.time()}

    from .routes import bp
    app.register_blueprint(bp)

    @app.before_request
    def _start():
        g.t0, g.rid = time.perf_counter(), request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]

    @app.after_request
    def _finish(resp):
        ms = (time.perf_counter() - g.t0) * 1000
        resp.headers["X-Request-ID"] = g.rid
        app.logger.info("%s %s %s %.1fms rid=%s", request.method, request.path, resp.status_code, ms, g.rid)
        return resp

    def err(code, msg):
        return jsonify({"error": msg}), code

    app.register_error_handler(404, lambda e: err(404, "not found"))
    app.register_error_handler(405, lambda e: err(405, "method not allowed"))
    app.register_error_handler(413, lambda e: err(413, "upload too large"))
    app.register_error_handler(500, lambda e: err(500, "internal server error"))
    return app
