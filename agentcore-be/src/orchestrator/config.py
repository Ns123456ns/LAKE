from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class OrchestratorSettings:
    semantic_cache_table: str
    sessions_table: str
    user_cache_table: str
    idempotency_table: str
    environment: str
    aws_region: str
    callback_hmac_secret: str | None = None
    callback_url: str | None = None
    agentcore_runtime_arn: str | None = None
    bedrock_model_id: str = "us.anthropic.claude-sonnet-4-6-20251001-v1:0"
    haiku_model_id: str = "us.anthropic.claude-haiku-4-5-20251001-v1:0"
    titan_embed_model_id: str = "amazon.titan-embed-text-v2:0"
    cache_similarity_threshold: float = 0.92

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "OrchestratorSettings":
        source = env if env is not None else os.environ
        required = {
            "SEMANTIC_CACHE_TABLE": source.get("SEMANTIC_CACHE_TABLE"),
            "SESSIONS_TABLE": source.get("SESSIONS_TABLE"),
            "USER_CACHE_TABLE": source.get("USER_CACHE_TABLE"),
            "IDEMPOTENCY_TABLE": source.get("IDEMPOTENCY_TABLE"),
            "ENVIRONMENT": source.get("ENVIRONMENT"),
            "AWS_REGION": source.get("AWS_REGION") or source.get("AWS_DEFAULT_REGION"),
        }
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise ValueError(f"Missing required orchestrator env vars: {', '.join(missing)}")

        return cls(
            semantic_cache_table=str(required["SEMANTIC_CACHE_TABLE"]),
            sessions_table=str(required["SESSIONS_TABLE"]),
            user_cache_table=str(required["USER_CACHE_TABLE"]),
            idempotency_table=str(required["IDEMPOTENCY_TABLE"]),
            environment=str(required["ENVIRONMENT"]),
            aws_region=str(required["AWS_REGION"]),
            callback_hmac_secret=source.get("CALLBACK_HMAC_SECRET"),
            callback_url=source.get("CALLBACK_URL"),
            agentcore_runtime_arn=source.get("AGENTCORE_RUNTIME_ARN"),
            bedrock_model_id=source.get("BEDROCK_MODEL_ID", cls.bedrock_model_id),
            haiku_model_id=source.get("HAIKU_MODEL_ID", cls.haiku_model_id),
            titan_embed_model_id=source.get("TITAN_EMBED_MODEL_ID", cls.titan_embed_model_id),
            cache_similarity_threshold=float(source.get("CACHE_SIMILARITY_THRESHOLD", "0.92")),
        )

