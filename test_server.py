"""Server tests. Unit tests use an in-memory stand-in for Redis; the last test
talks to a real Redis and is skipped when none is reachable (CI provides one)."""
import pytest
import redis

import Einstein
from server import app


class FakeRedis:
    def __init__(self, up=True):
        self.up, self.lists = up, {}

    def _check(self):
        if not self.up:
            raise redis.exceptions.ConnectionError("fake redis is down")

    def ping(self):
        self._check()
        return True

    def lpush(self, key, value):
        self._check()
        self.lists.setdefault(key, []).insert(0, value)
        return len(self.lists[key])


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(Einstein, "r", fake)
    return fake


@pytest.fixture
def client(fake_redis):
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health_is_liveness_only(client, fake_redis):
    fake_redis.up = False
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "healthy"


def test_ready_when_redis_answers(client):
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json["redis"] == "ok"


def test_not_ready_when_redis_is_down(client, fake_redis):
    fake_redis.up = False
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json["redis"] == "unreachable"


def test_cycle_records_payload(client, fake_redis):
    payload = {"test": "data"}
    response = client.post("/cycle", json=payload)
    assert response.status_code == 200
    assert response.json == {"status": "ok", "payload": payload}
    assert fake_redis.lists["coldfold:cycles"] == [str(payload)]


@pytest.mark.parametrize("kwargs", [
    {},                                              # no body
    {"data": "not json", "content_type": "text/plain"},
    {"json": [1, 2, 3]},                             # JSON, but not an object
    {"json": "a string"},
])
def test_cycle_rejects_bad_payload(client, fake_redis, kwargs):
    response = client.post("/cycle", **kwargs)
    assert response.status_code == 400
    assert fake_redis.lists == {}


def test_cycle_reports_redis_outage(client, fake_redis):
    fake_redis.up = False
    response = client.post("/cycle", json={"a": 1})
    assert response.status_code == 503
    assert response.json["error"] == "redis unavailable"


def test_cycle_rejects_get(client):
    assert client.get("/cycle").status_code == 405


def test_importing_api_does_not_start_a_server():
    import api  # would block here if app.run executed on import
    assert api.app is app


def test_cycle_against_real_redis():
    if not Einstein.redis_ready():
        pytest.skip("no Redis reachable at REDIS_HOST")
    app.config["TESTING"] = True
    with app.test_client() as c:
        response = c.post("/cycle", json={"integration": True})
    assert response.status_code == 200
