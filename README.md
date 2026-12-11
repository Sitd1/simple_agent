# simple_agent

Шаблон агента на [LangGraph](https://langchain-ai.github.io/langgraph/). Граф, узлы, промпты и инфраструктура разложены по отдельным слоям, а клиенты LLM передаются в граф при вызове через `context_schema`. Поэтому граф компилируется один раз, не зависит от конкретных клиентов и тестируется без сети.

## Быстрый старт

Нужны [uv](https://docs.astral.sh/uv/) и Python версии, указанной в `pyproject.toml`.

```bash
uv sync                          # окружение + пакет в editable-режиме
cp .env.example .env             # заполните ключи
uv run python -m simple_agent    # запуск агента
uv run pytest                    # тесты
```

Команды выполняются из корня проекта. Для трассировки поднимите Langfuse и заполните `LANGFUSE_*` в `.env` по [инструкции](docs/langfuse.md). Для работы без отправки трасс задайте `LANGFUSE_TRACING_ENABLED=false`.

## Диалог и память

Граф выполняет цикл `agent → tools → agent`, если модель запросила инструмент; иначе завершает ответ. Доступны калькулятор и текущие дата/время.

CLI сохраняет историю в SQLite. Параметры `--user` и `--thread` выбирают диалог; повторный запуск с теми же значениями продолжает его:

```bash
uv run python -m simple_agent --user student --thread lesson
```

По умолчанию используются пользователь `local_user` и диалог `cli`. Для выхода введите `exit`, `quit` или `выход`. Лимит шагов графа за один ответ — 10.

## Структура

```
src/simple_agent/
├── __main__.py           # chat(): сборка и ресурсы; agent_loop_cli(): диалог
├── bootstrap/
│   ├── graph_deps.py     # build_graph_deps(): создаёт реальные клиенты из настроек
│   ├── helpers.py        # make_run_config(): память, лимит шагов и callbacks
│   └── tracing.py        # build_tracing(): клиент Langfuse и callback
├── config/               # Settings (pydantic-settings), по файлу на секцию
├── graph/
│   ├── deps.py           # GraphDeps: что нужно узлам
│   ├── state.py          # состояние графа
│   ├── graph.py          # build_graph() возвращает скомпилированный граф
│   ├── nodes/            # узлы: async (state, runtime) -> dict
│   ├── conditions/       # функции ветвления для add_conditional_edges
│   ├── prompts/          # тексты промптов, шаблоны промптов
│   ├── tools/            # встроенные инструменты
│   └── schemas/          # Pydantic-схемы аргументов инструментов
└── infrastructure/       # клиент LLM и SQLite-checkpointer
tests/                    # conftest.py с фейковыми зависимостями
docs/                     # локальный запуск и подключение Langfuse
notebooks/                # эксперименты (в .gitignore)
```

## Как устроены зависимости

```
.env → Settings → build_graph_deps() → GraphDeps → graph.ainvoke(..., context=deps) → runtime.context в узлах
```

Шаблон держится на трёх правилах:

- Узлы не импортируют `infrastructure` и не читают настройки. Всё, что им нужно, они получают из `runtime.context`.
- Клиент LLM для графа создаётся в `bootstrap/graph_deps.py`.
- Клиент LLM передаётся при каждом вызове. Checkpointer передаётся при компиляции графа. В тестах вместо реальной модели используется фейковая.

`chat()` загружает `.env`, создаёт зависимости и конфигурацию запуска, открывает SQLite-checkpointer и компилирует граф. Готовые граф, конфигурация и зависимости передаются в `agent_loop_cli()`, который читает ввод и выводит ответы. После завершения диалога checkpointer закрывается, а клиент Langfuse завершается в `finally` через `asyncio.to_thread(client.shutdown)`.

## Трассировка

`bootstrap/tracing.py` создаёт клиент Langfuse и `CallbackHandler` явно при запуске CLI. Обработчик передаётся в `graph.ainvoke()` через `RunnableConfig.callbacks`; граф, узлы и `GraphDeps` не зависят от Langfuse. SDK отправляет трассы в фоне, без `flush()` после каждого ответа.

Это часть observability проекта: трассы помогают разбирать выполнение графа, вызовы модели и инструментов. Отдельный сбор метрик и диагностических логов приложения пока не настроен. `--user` и `--thread` используются для памяти SQLite; отдельной привязки к полям пользователя и сессии Langfuse в коде нет.

Локальный сервер, ключи, проверка подключения и устранение проблем описаны в [docs/langfuse.md](docs/langfuse.md).

## Конфигурация

Настройки читаются из переменных окружения и файла `.env`. Префиксы `LLM_` и `STORAGE_` задаются в `src/simple_agent/config/`.

```dotenv
LLM_MODEL=anthropic/claude-haiku-4.5
LLM_API_KEY=...
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_TEMPERATURE=0.1
LLM_TIMEOUT_SECONDS=300

STORAGE_SQLITE_PATH=data/checkpoints.db
```

Выше перечислены настройки LLM и хранилища; кроме API-ключа, показаны значения по умолчанию. Для ключа и модели также поддерживаются имена `OPENROUTER_API_KEY` и `OPENROUTER_MODEL`. Относительный путь SQLite разрешается от корня проекта. Настройки `LANGFUSE_*` читает SDK из окружения после `load_dotenv()` в CLI; они не входят в Pydantic Settings проекта.

## Как добавить узел

1. **Промпт.** Создайте `graph/prompts/<name>_prompt.py` с константой промпта.

2. **Схема**, если нужен structured output. Опишите Pydantic-модель в `graph/schemas/`.

3. **Узел.** Создайте `graph/nodes/<name>_node.py`. Узел получает состояние и `runtime`, а возвращает только изменившиеся поля состояния:

   ```python
   from langgraph.runtime import Runtime

   from simple_agent.graph.deps import GraphDeps
   from simple_agent.graph.prompts.summarize_prompt import SUMMARIZE_PROMPT
   from simple_agent.graph.state import State


   async def summarize_node(state: State, runtime: Runtime[GraphDeps]) -> dict:
       messages = [("system", SUMMARIZE_PROMPT), *state["messages"]]
       answer = await runtime.context.llm.ainvoke(messages)
       return {"messages": [answer]}
   ```

4. **Регистрация.** Добавьте узел и рёбра в `graph/graph.py`. Если после узла нужно ветвление, функцию выбора положите в `graph/conditions/`. Тип `Literal` в её аннотации позволяет LangGraph правильно отрисовать граф:

   ```python
   # graph/conditions/example_condition.py
   from typing import Literal

   from simple_agent.graph.state import State


   def route_after_example(state: State) -> Literal["summarize", "__end__"]:
       return "summarize" if len(state["messages"]) > 10 else "__end__"
   ```

   ```python
   # graph/graph.py
   builder.add_node("summarize", summarize_node)
   builder.add_conditional_edges("example", route_after_example)
   builder.add_edge("summarize", END)
   ```

5. **Тест.** Добавьте проверку в `tests/`, используя фикстуру `make_deps`.

## Как добавить зависимость

Например, клиент базы данных или поиска:

1. Фабрика клиента в `infrastructure/`.
2. Секция настроек в `config/` и переменные в `.env.example`.
3. Поле в `GraphDeps` (`graph/deps.py`).
4. Создание клиента в `build_graph_deps()` (`bootstrap/graph_deps.py`).
5. Фейковая реализация в `tests/conftest.py`.

Эти шаги относятся к зависимостям, которые используют узлы. Трассировка подключается отдельно через callbacks и не требует поля в `GraphDeps`.

## Тесты

Тесты не ходят в сеть. Фикстура `make_deps` из `tests/conftest.py` создаёт зависимости с фейковой моделью, которая возвращает заданные ответы. Это наследник `GenericFakeChatModel` с реализацией `bind_tools`.

```python
from simple_agent.graph.graph import build_graph


async def test_graph_answers(make_deps):
    graph = build_graph()
    deps = make_deps("Привет!")
    result = await graph.ainvoke({"messages": [("user", "hello")]}, context=deps)
    assert result["messages"][-1].content == "Привет!"
```

```bash
uv run pytest
```

## Ноутбуки

Ноутбуки в `notebooks/` работают в окружении проекта, поэтому в качестве ядра выберите `.venv`. Пакет установлен в editable-режиме, а чтобы изменения в `src/` подхватывались без перезапуска ядра, включите autoreload:

```python
%load_ext autoreload
%autoreload 2

from simple_agent.bootstrap.graph_deps import build_graph_deps
from simple_agent.graph.graph import build_graph

graph = build_graph()  # без сохранения истории между вызовами
result = await graph.ainvoke({"messages": [("user", "Привет")]}, context=build_graph_deps())
```
