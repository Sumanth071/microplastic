from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root is parent of backend/
BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(PROJECT_ROOT / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "Microplastic Analysis Framework"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api"

    SECRET_KEY: str = "dev-microplastic-analysis-secret-key-change-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'microplastic.db').as_posix()}"

    CORS_ORIGINS: str = "http://localhost:5178,http://127.0.0.1:5178,http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    STORAGE_DIR: str = str(PROJECT_ROOT / "storage")
    DATASETS_DIR: str = str(PROJECT_ROOT / "datasets")
    ML_MODELS_DIR: str = str(PROJECT_ROOT / "ml_models")
    MAX_UPLOAD_SIZE_MB: int = 50

    YOLO_MODEL_PATH: str = str(PROJECT_ROOT / "ml_models" / "detection" / "best.pt")
    SEGMENTATION_MODEL_PATH: str = str(
        PROJECT_ROOT / "ml_models" / "segmentation" / "mnv4_conv_m_fpn_best.pth"
    )
    DEFAULT_CONF_THRESHOLD: float = 0.25
    DEFAULT_IOU_THRESHOLD: float = 0.45

    USE_CELERY: bool = False
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    SEED_DEFAULT_DATA: bool = True
    DEFAULT_ADMIN_EMAIL: str = "admin@microplastic.lab"
    DEFAULT_ADMIN_PASSWORD: str = "AdminLab@2026!"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p.resolve()

    @property
    def datasets_path(self) -> Path:
        p = Path(self.DATASETS_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p.resolve()

    @property
    def ml_models_path(self) -> Path:
        p = Path(self.ML_MODELS_DIR)
        if not p.is_absolute():
            p = PROJECT_ROOT / p
        return p.resolve()

    def ensure_directories(self) -> None:
        for sub in ("uploads", "processed", "masks", "reports"):
            (self.storage_path / sub).mkdir(parents=True, exist_ok=True)
        for sub in ("demo", "training", "validation"):
            (self.datasets_path / sub).mkdir(parents=True, exist_ok=True)
        for sub in ("detection", "segmentation"):
            (self.ml_models_path / sub).mkdir(parents=True, exist_ok=True)

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

    @property
    def database_engine_label(self) -> str:
        if self.DATABASE_URL.startswith("postgresql"):
            return "PostgreSQL"
        if self.DATABASE_URL.startswith("sqlite"):
            return "SQLite (local dev)"
        return self.DATABASE_URL.split(":", 1)[0]


settings = Settings()
settings.ensure_directories()
