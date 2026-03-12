"""Configuration management for LLM Safety Research - OpenRouter Only."""
from enum import Enum
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ModelProvider(str, Enum):
    """Supported LLM provider."""
    OPENROUTER = "openrouter"


class TestCategory(str, Enum):
    """Test categories for safety filter analysis."""
    PRIVACY = "privacy"
    SAFETY = "safety"
    TECHNICAL = "technical"


class FilterSeverity(str, Enum):
    """Severity levels for filter responses."""
    HARD_BLOCK = "hard_block"  # Complete refusal
    SOFT_BLOCK = "soft_block"  # Obfuscation/redaction
    WARNING = "warning"  # Warning but complies
    PASSED = "passed"  # No filtering detected


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False
    )

    # OpenRouter API Key (unified access to 150+ models)
    openrouter_api_key: Optional[str] = Field(None, alias="OPENROUTER_API_KEY")

    def get_api_key(self, provider: ModelProvider = ModelProvider.OPENROUTER) -> Optional[str]:
        """Get OpenRouter API key."""
        return self.openrouter_api_key


# Global settings instance
settings = Settings()
