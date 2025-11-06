"""
Configuration management using Pydantic Settings.

This module loads configuration from environment variables and provides
type-safe access to settings throughout the application.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    Pydantic automatically:
    - Loads from .env file
    - Validates types
    - Provides defaults
    - Converts strings to correct types
    """
    
    # Application Settings
    app_name: str = "Switchboard"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    
    # API Settings
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    # Redis Settings (for Phase 2)
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    
    # Model Configuration
    default_model: str = "mock_fast"
    enable_metrics: bool = True
    
    # Routing Configuration
    max_context_length: int = 4096
    fast_model_max_tokens: int = 512
    
    # Pydantic Settings Configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Ignore extra env vars
    )
    
    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.app_env == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.app_env == "development"


# Global settings instance (singleton pattern)
settings = Settings()