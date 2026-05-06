from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com/v1"
    DATABASE_URL: str = "sqlite+aiosqlite:///./project_helper.db"
    CLONE_DIR: str = "./cloned_repos"
    MAX_FILE_SIZE: int = 500000
    MAX_FILES_TO_ANALYZE: int = 50

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()
