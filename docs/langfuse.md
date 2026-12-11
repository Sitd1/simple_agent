# Langfuse рядом с агентом

Агент работает на хосте через `uv`, Langfuse — отдельным Docker Compose-проектом в соседнем каталоге. Копировать инфраструктуру Langfuse в этот репозиторий не требуется. История диалога остаётся в SQLite агента, трассы хранятся в Langfuse.

## Локальный сервер

Нужны Git, OpenSSL и Docker с Compose (на macOS подойдёт Docker Desktop).

Из корня `simple_agent`:

```bash
git clone https://github.com/langfuse/langfuse.git ../langfuse
cd ../langfuse
```

Используйте официальный `docker-compose.yml`: он поднимает веб-интерфейс, worker и необходимые сервисы хранения. В проекте установлен Python SDK v5, которому нужен сервер Langfuse v4 версии не ниже 4.59.0. См. [совместимость SDK](https://langfuse.com/docs/observability/sdk/overview).

Перед первым запуском создайте **в каталоге Langfuse** файл `.env` с секретами по шагу **Create the secrets** в [официальной инструкции Docker Compose](https://langfuse.com/self-hosting/deployment/docker-compose). Он содержит готовый генератор; пароли Postgres и MinIO должны совпадать с соответствующими строками подключения. Этот `.env` отличается от настроек агента.

```bash
docker compose up -d
docker compose ps
curl --fail http://localhost:3000/api/public/health
```

Дождитесь успешного health check; первый запуск может занять несколько минут. Откройте [локальный Langfuse](http://localhost:3000), зарегистрируйте пользователя, создайте организацию и проект. В настройках проекта создайте API-ключи.

Стандартный Compose публикует веб-интерфейс на порту `3000`, MinIO на `9090` и AI Gateway на `3031`. Gateway для трассировки агента настраивать не нужно. Если порты заняты, проверьте раздел о портах в официальной инструкции. Этот вариант предназначен для локальной разработки.

## Настройки агента

Вернитесь в корень `simple_agent` и заполните его `.env` ключами созданного проекта:

```dotenv
LANGFUSE_TRACING_ENABLED=true
LANGFUSE_BASE_URL=http://localhost:3000
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
```

Это ключи Langfuse, отдельно от `LLM_API_KEY`. Не добавляйте `.env` с ключами в Git. Переменные окружения процесса имеют приоритет над значениями, загружаемыми обычным `load_dotenv()`.

Проверить аутентификацию можно из корня агента:

```bash
uv run python -c 'from dotenv import load_dotenv; load_dotenv(); from langfuse import get_client; assert get_client().auth_check(), "Langfuse auth failed"; print("Langfuse auth OK")'
```

Затем запустите диалог:

```bash
uv run python -m simple_agent --user student --thread lesson
```

Задайте вопрос, например `Сколько будет 2 + 2 * 2?`, завершите чат командой `exit` и откройте трассы проекта в Langfuse. Данные могут появиться с задержкой после отправки.

Чтобы работать без отправки трасс, задайте `LANGFUSE_TRACING_ENABLED=false` в `.env` агента.

## Как подключено в коде

- `chat()` загружает `.env`, затем вызывает `bootstrap/tracing.py:build_tracing()`.
- Фабрика получает клиент SDK и создаёт LangChain `CallbackHandler`; инициализации при импорте нет.
- `make_run_config()` добавляет handler в `callbacks`. Конфигурация передаётся каждому вызову графа внутри `agent_loop_cli()`.
- Граф и узлы не импортируют Langfuse; `GraphDeps` содержит зависимости для работы узлов.
- Отправка идёт в фоне. Внешний `finally` в `chat()` вызывает `await asyncio.to_thread(client.shutdown)` после закрытия checkpointer. Отдельный `flush()` после каждого ответа не нужен.

Трассы позволяют исследовать выполнение графа и вложенные вызовы. Сбор метрик приложения и отдельное диагностическое логирование пока не добавлены. Параметры `--user` и `--thread` изолируют память SQLite; поля пользователя и сессии Langfuse отдельно не заполняются. Трассы могут содержать сообщения и результаты инструментов — учитывайте это при выборе данных для экспериментов.

## Если трасс нет

- Проверьте `LANGFUSE_TRACING_ENABLED`, адрес и ключи в окружении агента, затем перезапустите CLI.
- Убедитесь, что смотрите проект, которому принадлежат ключи.
- Для агента на хосте адрес — `http://localhost:3000`. В контейнере `localhost` указывает на сам контейнер; при переносе агента в Docker адрес потребуется изменить.
- При недоступном сервере проверьте health check и логи из каталога Langfuse:

  ```bash
  docker compose logs --tail=100 langfuse-web langfuse-worker
  ```

## Остановка

Из каталога Langfuse:

```bash
docker compose down
```

Данные сохраняются в Docker volumes. Для следующего запуска используйте `docker compose up -d`. Флаг `-v` при остановке удаляет volumes вместе с данными; для обычной остановки он не нужен.
