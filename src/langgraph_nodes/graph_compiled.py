from langgraph.graph import StateGraph, START, END
from schema.messagesState import State
from langgraph.types import RetryPolicy
from langgraph_nodes import agent,should_continue,tools_node

build = StateGraph(State)
build.add_node('agent',agent)
build.add_node('tools',tools_node,retry_policy=RetryPolicy(max_attempts=3, backoff_factor=2.0))
build.add_edge(START,'agent')
build.add_conditional_edges(
    "agent",
    should_continue,
    ["tools", END]
)
build.add_edge('tools','agent')
GRAPH=build.compile()