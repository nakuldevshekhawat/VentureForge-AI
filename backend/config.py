"""
VentureForge AI — Application Configuration
Loads all settings from environment variables with type validation.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # -------------------------------------------------------------------------
    # IBM watsonx.ai
    # -------------------------------------------------------------------------
    watsonx_api_key: str = ""
    watsonx_project_id: str = ""
    watsonx_url: str = "https://us-south.ml.cloud.ibm.com"
    watsonx_llm_model_id: str = "ibm/granite-13b-chat-v2"
    watsonx_embed_model_id: str = "ibm/slate-125m-english-rtrvr"

    # -------------------------------------------------------------------------
    # IBM Cloudant
    # -------------------------------------------------------------------------
    cloudant_url: str = ""
    cloudant_apikey: str = ""
    cloudant_db_users: str = "vf_users"
    cloudant_db_projects: str = "vf_projects"
    cloudant_db_agent_runs: str = "vf_agent_runs"

    # -------------------------------------------------------------------------
    # IBM Cloud Object Storage
    # -------------------------------------------------------------------------
    cos_api_key: str = ""
    cos_instance_crn: str = ""
    cos_endpoint: str = "https://s3.us-south.cloud-object-storage.appdomain.cloud"
    cos_auth_endpoint: str = "https://iam.cloud.ibm.com/identity/token"
    cos_kb_bucket: str = "ventureforge-knowledge-base"
    cos_outputs_bucket: str = "ventureforge-outputs"

    # -------------------------------------------------------------------------
    # IBM App ID
    # -------------------------------------------------------------------------
    appid_issuer: str = ""
    appid_jwks_uri: str = ""
    appid_client_id: str = ""
    appid_bypass: bool = True  # Set False in production

    # -------------------------------------------------------------------------
    # Milvus
    # -------------------------------------------------------------------------
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_collection: str = "knowledge_chunks"
    milvus_embedding_dim: int = 384

    # -------------------------------------------------------------------------
    # Redis
    # -------------------------------------------------------------------------
    redis_url: str = "redis://localhost:6379/0"

    # -------------------------------------------------------------------------
    # Application
    # -------------------------------------------------------------------------
    app_env: Literal["development", "staging", "production"] = "development"
    app_secret_key: str = "changeme-local-dev-only"
    frontend_url: str = "http://localhost:5173"
    rate_limit_per_minute: int = 10
    conversation_window_size: int = 10
    conversation_ttl_hours: int = 24
    log_level: str = "INFO"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton. Call this anywhere in the codebase."""
    return Settings()
