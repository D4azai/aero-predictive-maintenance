import json

import pytest
from pydantic import ValidationError

from aero_maintenance.utils.config import Settings
from aero_maintenance.utils.logging import configure_logging


def test_environment_override(monkeypatch, tmp_path):
    monkeypatch.setenv("AERO_DATA_ROOT", str(tmp_path))
    settings = Settings(_env_file=None)
    assert settings.layer_path("bronze") == tmp_path / "bronze"
    assert not (tmp_path / "bronze").exists()


def test_invalid_config():
    with pytest.raises(ValidationError):
        Settings(log_level="INVALID", _env_file=None)
    with pytest.raises(ValueError):
        Settings(_env_file=None).layer_path("../secret")


def test_logging_is_json_and_idempotent(capsys):
    configure_logging()
    logger = configure_logging()
    logger.info("pipeline ready")
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["message"] == "pipeline ready"
    assert len(logger.handlers) == 1


def test_compose_isolation():
    from pathlib import Path

    import yaml

    config = yaml.safe_load(Path("docker-compose.yml").read_text())
    services = config["services"]
    assert services["airflow-db"]["profiles"] == ["airflow"]
    assert services["postgres"]["volumes"] != services["airflow-db"]["volumes"]
    assert all("healthcheck" in service for service in services.values())
