from typing import Any
from collections.abc import Callable

from langchain_core.messages import BaseMessage
from langchain_core.messages.utils import count_tokens_approximately, trim_messages

from simple_agent.config.context_config import ContextConfig
from simple_agent.context.exceptions import ContextWindowExceededError
from simple_agent.context.split_history import split_history



class ContextWindowManager:
    def __init__(
            self,
            config: ContextConfig,
            token_counter: Callable[[list[BaseMessage]], int],
            soft_limit: int = None,
            hard_limit: int = None,
    ):
        self.config = config
        self.token_counter = token_counter
        self.soft_limit = soft_limit if soft_limit is not None else config.soft_limit
        self.hard_limit = hard_limit if hard_limit is not None else config.hard_limit


    def prepare_messages(
        self,
        messages: list[BaseMessage],
    ) -> list[BaseMessage]:
        previous_context, current_context = split_history(messages)
        previous_context, current_context = self._trim_context(previous_context, current_context)
        return previous_context + current_context

    # Todo: мысли вслух
    # Можно вынести данные блок в отдельную функцию (модуль)
    def _trim_context(
            self,
            previous_context,
            current_context,
    ):
        previous_context_token_count = self.token_counter(previous_context)
        current_context_token_count = self.token_counter(current_context)
        total_token_count = previous_context_token_count + current_context_token_count

        if total_token_count <= self.soft_limit:
            return previous_context, current_context

        elif current_context_token_count <= self.hard_limit:
            # если текущий контекст очень большой, то жервтуем историей
            # делаем так, потом уже будем подставлять более сложные механизмы
            previous_context_token_limit = self.soft_limit - current_context_token_count
            if previous_context_token_limit <= 0:
                return [], current_context

            previous_context = trim_messages(
                previous_context,
                max_tokens=previous_context_token_limit,
                strategy="last",
                token_counter=self.token_counter,
                start_on="human"
            )

            return previous_context, current_context

        # количество токенов превышает hard_limit
        else:
            # нужно как-то сделать так, чтобы current_context помещалось в окно контекста.
            raise ContextWindowExceededError(
                f"Current context exceeds hard limit: "
                f"{current_context_token_count} > {self.hard_limit}"
            )

