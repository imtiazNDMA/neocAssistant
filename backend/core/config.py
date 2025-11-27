"""
Configuration settings for neocGPT application.
"""

from pydantic_settings import BaseSettings
from typing import List, Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "neocGPT"
    DEBUG: bool = False
    VERSION: str = "0.1.0"

    # API
    API_V1_STR: str = "/api/v1"
    ALLOWED_HOSTS: List[str] = ["*"]

    # Ollama
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "mistral:latest"  # Using available model for testing
    FALLBACK_MODELS: List[str] = [
        "gpt-oss:120b",
        "llama3.2:3b",
        "llama3.2:1b",
        "qwen2.5:1.5b",
        "llama3.1:8b",
        "llama3:8b",
    ]

    # Vector Database
    VECTOR_DB_PATH: str = "./data/vector_db"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Redis Cache
    REDIS_ENABLED: bool = True
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    CACHE_TTL_SECONDS: int = 3600

    # Logging
    LOG_LEVEL: str = "INFO"

    # File Storage
    UPLOAD_DIR: str = "./data/uploads"
    MAX_FILE_SIZE: int = 100 * 1024 * 1024

    # Agent Configuration
    MAX_REASONING_STEPS: int = 5
    TOOL_EXECUTION_TIMEOUT: int = 30
    AGENT_TEMPERATURE: float = 0.7
    ENABLE_TOOL_USE: bool = True

    # External APIs
    EXTERNAL_DATA_CACHE_TTL: int = 300  # 5 minutes
    WEATHER_API_TIMEOUT: int = 10
    EARTHQUAKE_API_TIMEOUT: int = 10

    # Early Warning System
    WEATHER_RISK_THRESHOLD: int = 3
    SEISMIC_RISK_THRESHOLD: int = 2
    COMBINED_RISK_THRESHOLD: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()
