from langfuse import Langfuse, get_client
from langfuse.langchain import CallbackHandler


def build_tracing() -> tuple[Langfuse, CallbackHandler]:
    client = get_client()
    handler = CallbackHandler()
    return client, handler
