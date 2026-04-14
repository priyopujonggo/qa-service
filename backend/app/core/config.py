from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    APP_NAME: str = "QA Service"
    VERSION: str = "1.0.0"
    DATA_DIR: Path = Path("data")
    CHUNK_SIZE: int = 300
    CHUNK_OVERLAP: int = 50
    TOP_K_CHUNKS: int = 5
    TOP_K_SENTENCES: int = 3 
    CACHE_MAX_SIZE: int = 128
    MIN_SCORE_THRESHOLD: float = 0.01
 
    class Config:
        env_file = ".env"
 
 
settings = Settings()
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
 