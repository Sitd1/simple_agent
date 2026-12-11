from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from simple_agent.config.storage_config import StorageConfig, build_storage_config


@asynccontextmanager
async def manage_sqlite_checkpointer(
    config: StorageConfig | None = None
    ) -> AsyncIterator[AsyncSqliteSaver]:
    cfg = config if config is not None else build_storage_config()
    cfg.ensure_dir()
    async with AsyncSqliteSaver.from_conn_string(str(cfg.sqlite_path)) as saver:
        yield saver
