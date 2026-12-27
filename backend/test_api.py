from fastapi.testclient import TestClient

from backend.app import app

client = TestClient(app)


def test_sensor_validation():
    assert client.get("/api/engines/example/history?sensor=22").status_code == 422


def test_openapi_contract():
    schema = client.get("/openapi.json").json()
    assert "/api/predictions" in schema["paths"]
    assert "/api/fleet" in schema["paths"]


def test_missing_engine(monkeypatch):
    monkeypatch.setattr("backend.app.query", lambda *args: [])
    assert client.get("/api/engine?key=unknown").status_code == 404


def test_history_uses_bound_parameters(monkeypatch):
    calls = []

    def capture(sql, params=()):
        calls.append((sql, params))
        return [{"cycle": 1, "value": 42.0}]

    monkeypatch.setattr("backend.app.query", capture)
    response = client.get("/api/engines/example/history?sensor=3")
    assert response.status_code == 200
    assert calls[0][1] == ("example", 3)
    assert "example" not in calls[0][0]
