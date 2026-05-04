from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class FrontendSettings(BaseSettings):
    """
    Frontend configuration settings.
    """

    aws_default_region: str = "us-east-1"

    agentcore_runtime_arn: Optional[str] = None

    streamlit_server_port: int = 8501
    streamlit_server_address: str = "0.0.0.0"

    log_level: str = "INFO"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_ignore_empty=True,
        extra="ignore"
    )

settings = FrontendSettings()