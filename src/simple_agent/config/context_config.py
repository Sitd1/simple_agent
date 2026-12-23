from functools import lru_cache
from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from simple_agent.config.base import ConfigBase


class ContextConfig(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="CONTEXT_")

    soft_limit: int = Field(default=8_000, gt=0)
    hard_limit: int = Field(default=16_000, gt=0)
    chars_per_token: float = Field(default=3.0, gt=0)

    @model_validator(mode="after")
    def validate_limits(self) -> Self:
        if self.soft_limit > self.hard_limit:
            raise ValueError(
                f"soft_limit ({self.soft_limit}) должен быть "
                f"меньше или равен hard_limit ({self.hard_limit})"
            )
        return self


@lru_cache()
def build_context_config() -> ContextConfig:
    return ContextConfig()


if __name__ == "__main__":
    print(build_context_config())
