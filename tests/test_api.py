import io

import pytest

from sentiment_api import create_app


@pytest.fixture
def client():
    return create_app({"TESTING": True, "RATE_LIMIT": 0}).test_client()


def post(c, path, **kw):
    return c.post(f"/api/v1/{path}", **kw)


def test_health_and_home(client):
    assert client.get("/api/v1/health").get_json() == {"status": "ok"}
    assert client.get("/").status_code == 200


def test_english_labels(client):
    lab = lambda t: post(client, "predict", json={"text": t}).get_json()["label"]
    assert lab("I love this, it is amazing!") == "positive"
    assert lab("This is terrible and I hate it.") == "negative"
    assert lab("The meeting is at 5 pm.") == "neutral"


def test_roman_urdu(client):
    lab = lambda t: post(client, "predict", json={"text": t}).get_json()["label"]
    assert lab("ye project bohat zabardast hai") == "positive"
    assert lab("bakwas service hai") == "negative"
    assert lab("ye acha nahi hai") == "negative"      # negation after the word
    assert lab("ye bura nahi hai") != "negative"


def test_validation(client):
    assert post(client, "predict", json={}).status_code == 400
    assert post(client, "predict", json={"text": "ok", "model": "x"}).status_code == 400
    assert post(client, "predict/batch", json={"texts": []}).status_code == 400


def test_cache(client):
    a = post(client, "predict", json={"text": "great stuff"}).get_json()
    b = post(client, "predict", json={"text": "great stuff"}).get_json()
    assert a["cached"] is False and b["cached"] is True
    assert client.get("/api/v1/stats").get_json()["cache"]["hits"] >= 1


def test_batch_summary(client):
    r = post(client, "predict/batch", json={"texts": ["good", "bad", "table"]}).get_json()
    assert r["count"] == 3 and r["summary"]["positive"] == 1 and r["summary"]["negative"] == 1


def test_csv(client):
    data = {"file": (io.BytesIO(b"id,text\n1,I love it\n2,I hate it\n"), "x.csv")}
    r = post(client, "predict/csv", data=data, content_type="multipart/form-data").get_json()
    assert r["count"] == 2 and r["summary"]["positive"] == 1
    bad = post(client, "predict/csv", data={"file": (io.BytesIO(b"a\n1\n"), "x.csv")}, content_type="multipart/form-data")
    assert bad.status_code == 400


def test_transformer_falls_back(client):
    r = post(client, "predict", json={"text": "great", "model": "transformer"})
    assert r.status_code == 200 and r.get_json()["label"] in ("positive", "negative", "neutral")


def test_rate_limit():
    c = create_app({"TESTING": True, "RATE_LIMIT": 3, "RATE_WINDOW": 60}).test_client()
    codes = [post(c, "predict", json={"text": "hi"}).status_code for _ in range(5)]
    assert codes[:3] == [200] * 3 and codes[3] == 429
    assert c.get("/api/v1/health").status_code == 200   # health is never limited


def test_api_key():
    c = create_app({"TESTING": True, "RATE_LIMIT": 0, "API_KEY": "secret"}).test_client()
    assert post(c, "predict", json={"text": "hi"}).status_code == 401
    assert post(c, "predict", json={"text": "hi"}, headers={"X-API-Key": "secret"}).status_code == 200
    assert c.get("/api/v1/health").status_code == 200
