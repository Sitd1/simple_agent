from collections.abc import Callable

from langchain_core.messages import BaseMessage
from langchain_core.messages.utils import trim_messages

from simple_agent.config.context_config import ContextConfig
from simple_agent.context.exceptions import ContextWindowExceededError
from simple_agent.context.split_history import split_history


class ContextWindowManager:
    """Управляет размером контекстного окна агента.

    При превышении soft_limit сокращает предыдущую историю,
    сохраняя текущий контекст целиком. Если текущий контекст
    превышает hard_limit, вызывает ContextWindowExceededError.
    """
    def __init__(
            self,
            config: ContextConfig,
            token_counter: Callable[[list[BaseMessage]], int],
    ):
        self.config = config
        self.soft_limit = config.soft_limit
        self.hard_limit = config.hard_limit
        self.token_counter = token_counter

    def prepare_messages(
        self,
        messages: list[BaseMessage],
    ) -> list[BaseMessage]:
        """Формирует список сообщений для передачи в LLM с учётом лимитов токенов."""
        previous_context, current_context = split_history(messages)
        previous_context, current_context = self._trim_context(previous_context, current_context)
        return previous_context + current_context

    def _trim_context(
            self,
            previous_context: list[BaseMessage],
            current_context: list[BaseMessage]
    ) -> tuple[list[BaseMessage], list[BaseMessage]]:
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

# Пример
# if __name__ == "__main__":
#     from functools import partial
#     from simple_agent.config.context_config import build_context_config
#     from langchain_core.messages.utils import count_tokens_approximately
#
#     token_counter = partial(count_tokens_approximately, chars_per_token=3)
#
#     cwm = ContextWindowManager(
#         build_context_config(),
#         token_counter
#     )
#     context = cwm.prepare_messages(messages=[])
