from langchain_core.messages import BaseMessage

from simple_agent.config.context_config import ContextConfig


class ContextWindowManager:
    def __init__(self, config: ContextConfig):
        self.config = config

    def prepare_messages(
        self,
        messages: list[BaseMessage],
    ) -> list[BaseMessage]:
        ...
