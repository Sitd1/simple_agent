from collections.abc import Callable

from langchain_core.messages import BaseMessage, SystemMessage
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
        system_message: SystemMessage
    ) -> list[BaseMessage]:
        """Формирует список сообщений для передачи в LLM с учётом лимитов токенов."""
        system_tokens = self.token_counter([system_message])
        previous_context, current_context = split_history(messages)
        previous_context, current_context = self._trim_context(
            previous_context,
            current_context,
            reserved_tokens=system_tokens
        )
        return [system_message, *previous_context, *current_context]

    def _trim_context(
            self,
            previous_context: list[BaseMessage],
            current_context: list[BaseMessage],
            reserved_tokens: int = 0
    ) -> tuple[list[BaseMessage], list[BaseMessage]]:
        soft_limit = self.soft_limit - reserved_tokens
        hard_limit = self.hard_limit - reserved_tokens

        previous_context_token_count = self.token_counter(previous_context)
        current_context_token_count = self.token_counter(current_context)
        total_token_count = previous_context_token_count + current_context_token_count

        if total_token_count <= soft_limit:
            return previous_context, current_context

        elif current_context_token_count <= hard_limit:
            # если текущий контекст очень большой, то жервтуем историей
            # делаем так, потом уже будем подставлять более сложные механизмы
            previous_context_token_limit = soft_limit - current_context_token_count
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
                f"Context exceeds hard limit: "
                f"{current_context_token_count + reserved_tokens} > {self.hard_limit} "
                f"(current={current_context_token_count}, reserved={reserved_tokens})"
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
