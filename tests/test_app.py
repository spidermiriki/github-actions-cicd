import pytest

from app.main import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json() == {"status": "ok"}


def test_api_info(client):
    r = client.get("/api/info")
    assert r.status_code == 200
    data = r.get_json()
    for key in ("app", "version", "commit", "hostname", "ip", "uptime_seconds"):
        assert key in data
    assert data["app"] == "heh-cicd-app"


def test_index(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "HEH CI/CD App" in r.get_data(as_text=True)
