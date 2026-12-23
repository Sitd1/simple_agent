from functools import lru_cache

from pydantic_settings import SettingsConfigDict

from simple_agent.config.base import ConfigBase


class ContextConfig(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="CONTEXT_")

    soft_limit: int = 8_000
    hard_limit: int = 16_000
    chars_per_token: float = 3.0


@lru_cache()
def build_context_config() -> ContextConfig:
    return ContextConfig()
