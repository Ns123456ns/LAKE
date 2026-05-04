from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application configuration settings handled by Pydantic.
    Reads from environment variables (e.g., LAKE_MCP_URL) or uses defaults.
    """

    aws_default_region: str = "us-east-1"

    bedrock_model_id: str = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

    lake_mcp_url: str = "https://mcp.lake.com/mcp"
    lake_memory_id: Optional[str] = "LakeAgentMemory-dnArv78ZXB"

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore"
    )


settings = Settings()