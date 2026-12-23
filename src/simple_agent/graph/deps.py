from dataclasses import dataclass
from typing import Protocol
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage


class ContextManager(Protocol):
    """Интерфейс формирования контекста для LLM."""

    def prepare_messages(
        self,
        messages: list[BaseMessage],
    ) -> list[BaseMessage]:
        ...


@dataclass
class GraphDeps:
    llm: BaseChatModel
    context_manager: ContextManager
