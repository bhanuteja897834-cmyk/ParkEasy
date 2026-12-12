from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app
import app.main as main_module


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to ParkEasy API"
    }


def test_health_endpoint_when_database_is_connected(monkeypatch):
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )

    monkeypatch.setattr(
        main_module,
        "engine",
        mock_engine,
    )

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "connected",
    }

    mock_engine.connect.assert_called_once()
    mock_connection.execute.assert_called_once()


def test_health_endpoint_when_database_connection_fails(monkeypatch):
    mock_engine = MagicMock()
    mock_engine.connect.side_effect = Exception(
        "Database unavailable"
    )

    monkeypatch.setattr(
        main_module,
        "engine",
        mock_engine,
    )

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "detail": "Database connection failed"
    }
