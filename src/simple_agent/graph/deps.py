from dataclasses import dataclass
from typing import Protocol
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, SystemMessage


class ContextManager(Protocol):
    """Интерфейс формирования контекста для LLM."""

    def prepare_messages(
        self,
        messages: list[BaseMessage],
        system_message: SystemMessage,
    ) -> list[BaseMessage]:
        ...


@dataclass
class GraphDeps:
    llm: BaseChatModel
    context_manager: ContextManager
