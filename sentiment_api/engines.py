"""Sentiment engines + a service that adds caching and fallback."""
import threading

import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

from .cache import LRUCache
from .roman_urdu import LEXICON, NEGATORS, normalize

try:
    nltk.data.find("sentiment/vader_lexicon.zip")
except LookupError:
    nltk.download("vader_lexicon", quiet=True)


class VaderEngine:
    name = "vader"
    description = "NLTK VADER lexicon model (fast, English + basic Roman Urdu)"

    def __init__(self):
        self._sia = SentimentIntensityAnalyzer()
        self._sia.lexicon.update(LEXICON)
        neg = self._sia.constants.NEGATE
        if isinstance(neg, set):
            neg.update(NEGATORS)
        else:
            neg.extend(w for w in NEGATORS if w not in neg)

    def predict(self, text):
        s = self._sia.polarity_scores(normalize(text))
        c = s["compound"]
        label = "positive" if c >= 0.05 else "negative" if c <= -0.05 else "neutral"
        return {"label": label, "score": round(abs(c), 4), "details": s, "model": self.name}


class TransformerEngine:
    name = "transformer"
    description = "Hugging Face DistilBERT SST-2 (context aware, English only, needs torch)"
    MODEL = "distilbert-base-uncased-finetuned-sst-2-english"

    def __init__(self):
        self._pipe, self._lock = None, threading.Lock()

    def _load(self):
        with self._lock:
            if self._pipe is None:
                from transformers import pipeline  # lazy: API starts without torch
                self._pipe = pipeline("sentiment-analysis", model=self.MODEL)
        return self._pipe

    def predict(self, text):
        r = self._load()(text[:512])[0]
        return {"label": r["label"].lower(), "score": round(float(r["score"]), 4), "model": self.name}


class SentimentService:
    def __init__(self, cache_size=2048):
        self.engines = {e.name: e for e in (VaderEngine(), TransformerEngine())}
        self.cache = LRUCache(cache_size)

    def models(self):
        return [{"name": n, "description": e.description} for n, e in self.engines.items()]

    def analyze(self, text, model="vader"):
        key = (model, text)
        hit = self.cache.get(key)
        if hit is not None:
            return {**hit, "cached": True}
        try:
            out = self.engines[model].predict(text)
        except Exception as e:  # e.g. torch missing / no internet to download the model
            out = self.engines["vader"].predict(text)
            out["note"] = f"{model} unavailable ({type(e).__name__}); used vader"
        self.cache.set(key, out)
        return {**out, "cached": False}
