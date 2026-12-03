from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DB_PATH = (PROJECT_ROOT / "data" / "processed" / "urimaiq.db").as_posix()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "URIMAIQ"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = "urimaiq-dev-secret-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    DATABASE_URL: str = f"sqlite:///{DEFAULT_DB_PATH}"

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    ALLOW_MODEL_DOWNLOAD: bool = False
    VECTOR_INDEX_PATH: str = str(PROJECT_ROOT / "data" / "processed" / "scheme_index")

    ADMIN_EMAIL: str = "admin@urimaiq.org"
    ADMIN_PASSWORD: str = "ChangeMe!Urimaiq2026"
    ADMIN_FULL_NAME: str = "Platform Administrator"

    ASSESSMENT_RETENTION_DAYS: int = 90
    UPLOAD_MAX_SIZE_MB: int = 5
    RATE_LIMIT_PER_MINUTE: int = 120

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def resolved_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            rel = url[len("sqlite:///") :]
            p = Path(rel)
            if not p.is_absolute():
                # Resolve relative to backend/ if it starts with ../, else project root
                candidate = (PROJECT_ROOT / "backend" / p).resolve()
                candidate.parent.mkdir(parents=True, exist_ok=True)
                return f"sqlite:///{candidate.as_posix()}"
            p.parent.mkdir(parents=True, exist_ok=True)
        return url


settings = Settings()
