from __future__ import annotations
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "HNS - Home Network Security"
    debug: bool = False
    host: str = "127.0.0.1"
    port: int = 8002
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://localhost:4173",
        "http://localhost:8787",
        "http://127.0.0.1:8787",
    ]
    ws_push_interval: float = 2.0  # seconds between live pushes

    class Config:
        env_file = ".env"


settings = Settings()
