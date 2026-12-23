from simple_agent.bootstrap.context_manager import build_context_manager
from simple_agent.config.context_config import ContextConfig, build_context_config
from simple_agent.config.llm_config import BaseLLMConfig, build_llm_config
from simple_agent.graph.deps import GraphDeps
from simple_agent.infrastructure.llm_client import build_llm_client


def build_graph_deps(
    llm_config: BaseLLMConfig | None = None,
    context_config: ContextConfig | None = None,
) -> GraphDeps:

    llm = build_llm_client(
        llm_config or build_llm_config()
    )

    context_manager = build_context_manager(
        context_config or build_context_config()
    )

    return GraphDeps(
        llm=llm,
        context_manager=context_manager,
    )
