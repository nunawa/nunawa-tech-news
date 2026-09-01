from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).parents[2] / ".env",
        env_file_encoding="utf-8",
    )

    qdrant_url: str
    qdrant_api_key: str
    lm_studio_base_url: str
    lm_studio_api_key: SecretStr
    embedding_model: str = "harrier-oss-v1-0.6b"
    embedding_dimensions: int = 1024
    openrouter_api_key: SecretStr
    summary_model: str = "z-ai/glm-5.3-flash"
    fallback_model: str = "deepseek/deepseek-v4-flash-0731"
    s3_endpoint: str
    s3_bucket: str = "technews-feed"
    aws_access_key_id: str
    aws_secret_access_key: str
    cloudflare_deploy_hook_url: str
