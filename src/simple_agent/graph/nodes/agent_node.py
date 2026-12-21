from langchain_core.messages import SystemMessage
from langgraph.runtime import Runtime

from simple_agent.graph.prompts.agent_prompt import AGENT_SYS_PROMPT
from simple_agent.graph.deps import GraphDeps
from simple_agent.graph.state import State
from simple_agent.graph.tools import TOOLS



async def agent_node(state: State, runtime: Runtime[GraphDeps]) -> State:
    llm = runtime.context.llm.bind_tools(TOOLS)
    messages = [SystemMessage(content=AGENT_SYS_PROMPT), *state["messages"]] # нужно здесь управлять контекстом
    response = await llm.ainvoke(messages)
    return {'messages': [response]}
