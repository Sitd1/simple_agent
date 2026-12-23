from langchain_core.messages import SystemMessage
from langgraph.runtime import Runtime

from simple_agent.graph.prompts.agent_prompt import AGENT_SYS_PROMPT
from simple_agent.graph.deps import GraphDeps
from simple_agent.graph.state import State
from simple_agent.graph.tools import TOOLS



async def agent_node(state: State, runtime: Runtime[GraphDeps]) -> State:
    llm = runtime.context.llm.bind_tools(TOOLS)
    context_manager = runtime.context.context_manager

    messages = context_manager.prepare_messages(
        state["messages"],
        system_message=SystemMessage(content=AGENT_SYS_PROMPT)
    )

    response = await llm.ainvoke(messages)

    return {"messages": [response]}
