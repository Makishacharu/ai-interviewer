import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel


ROOT_DIR = Path(__file__).resolve().parents[3]
load_dotenv(ROOT_DIR / ".env")


class Settings(BaseModel):
    app_env: str = os.getenv("APP_ENV", "development")
    ai_provider: str = os.getenv("AI_PROVIDER", "ollama")
    secret_key: str = os.getenv(
        "SECRET_KEY", "local-development-key-change-before-sharing"
    )
    database_url: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{ROOT_DIR / 'app.db'}"
    )
    upload_dir: Path = Path(
        os.getenv("UPLOAD_DIR", str(ROOT_DIR / "backend" / "storage" / "resumes"))
    )
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "5"))
    ollama_base_url: str = os.getenv(
        "OLLAMA_BASE_URL", "http://localhost:11434"
    )
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:1b")
    ollama_embedding_model: str = os.getenv(
        "OLLAMA_EMBEDDING_MODEL", "all-minilm"
    )
    vector_db_path: Path = Path(
        os.getenv("VECTOR_DB_PATH", str(ROOT_DIR / "backend" / "storage" / "chroma"))
    )
    frontend_origin: str = os.getenv(
        "FRONTEND_ORIGIN", "http://localhost:5173"
    )


settings = Settings()
if not settings.upload_dir.is_absolute():
    settings.upload_dir = (ROOT_DIR / settings.upload_dir).resolve()
if not settings.vector_db_path.is_absolute():
    settings.vector_db_path = (ROOT_DIR / settings.vector_db_path).resolve()
