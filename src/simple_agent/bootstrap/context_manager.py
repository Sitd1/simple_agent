from functools import partial

from langchain_core.messages.utils import count_tokens_approximately

from simple_agent.config.context_config import ContextConfig
from simple_agent.context.manager import ContextWindowManager


def build_context_manager(config: ContextConfig) -> ContextWindowManager:
    token_counter = partial(
        count_tokens_approximately,
        chars_per_token=config.chars_per_token,
    )

    return ContextWindowManager(
        config=config,
        token_counter=token_counter,
    )
