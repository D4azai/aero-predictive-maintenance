"""Validated environment configuration; never print settings containing secrets."""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AERO_", env_file=".env", extra="ignore")
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    data_root: Path = Path("data")

    def layer_path(self, layer: Literal["bronze", "silver", "gold"]) -> Path:
        if layer not in {"bronze", "silver", "gold"}:
            raise ValueError("Unknown medallion layer")
        return self.data_root / layer
