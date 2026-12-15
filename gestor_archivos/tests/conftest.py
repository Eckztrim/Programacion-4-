import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def app(tmp_path, monkeypatch):
    """App real, pero con Mongo y KeyDB simulados en memoria (mongomock / fakeredis)."""
    import fakeredis
    import mongomock

    import extensions as xt
    server = fakeredis.FakeServer()
    monkeypatch.setattr(xt, "MongoClient", mongomock.MongoClient)
    monkeypatch.setattr(xt.redis.Redis, "from_url",
                        staticmethod(lambda url, **kw: fakeredis.FakeRedis(server=server, decode_responses=True)))

    from app import create_app
    return create_app({"TESTING": True, "DATABASE_URL": f"sqlite:///{tmp_path}/t.db",
                       "UPLOAD_DIR": str(tmp_path / "storage"), "UPLOADS_PER_HOUR": 5})


@pytest.fixture
def client(app):
    return app.test_client()


def make_user(client, name):
    assert client.post("/api/v1/auth/register", json={"username": name, "password": "password123"}).status_code == 201
    token = client.post("/api/v1/auth/login", json={"username": name, "password": "password123"}).get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
