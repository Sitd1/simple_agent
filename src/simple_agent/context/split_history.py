from langchain_core.messages import BaseMessage, HumanMessage


def split_history(
        messages: list[BaseMessage],
) -> tuple[list[BaseMessage], list[BaseMessage]]:
    """Разделяет историю сообщений по последнему HumanMessage.

     Args:
         messages: История сообщений диалога.

     Returns:
         Кортеж из двух списков:
         - previous_context — сообщения до последнего HumanMessage.
         - current_context — последнее HumanMessage и все сообщения после него.

         Если HumanMessage отсутствует, вся история считается текущим контекстом.
     """

    # Находим индекс последнего сообщения пользователя
    idx = next(
        (i for i in range(len(messages) - 1, -1, -1) if isinstance(messages[i], HumanMessage)),
        None
    )

    # в диалоге есть HumanMessage
    if idx is not None:
        previous_context = messages[:idx]
        current_context = messages[idx:]
        return previous_context, current_context

    # в диалоге нет HumanMessage
    else:
        previous_context = []
        current_context = messages
        return previous_context, current_context
