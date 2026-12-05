from uuid import uuid4

from agents.llm import AGENT_LLM

from langchain.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from prompts.systemprompt import system_prompt
from tools import get_table_schema,sql_db_query,tables_name,generate_visualization_config
from tools.visualization import is_visualization_requested


TOOLS = [sql_db_query,get_table_schema,tables_name,generate_visualization_config]

TOOLS_NAME = {tool.name: tool for tool in TOOLS}
llm_with_tools = AGENT_LLM.bind_tools(TOOLS)

def agent(state: dict):
    result = llm_with_tools.invoke([SystemMessage(content=system_prompt)]+state['messages'])
    question = next(
        (message.content for message in reversed(state["messages"])
         if isinstance(message, HumanMessage)),
        "",
    )
    visualization_was_attempted = any(
        isinstance(message, ToolMessage)
        and message.name == "generate_visualization_config"
        for message in state["messages"]
    )
    if (
        is_visualization_requested(str(question))
        and state.get("query")
        and state.get("query_result")
        and not state.get("visual")
        and not result.tool_calls
        and not visualization_was_attempted
    ):
        result = AIMessage(
            content="",
            tool_calls=[{
                "name": "generate_visualization_config",
                "args": {},
                "id": str(uuid4()),
                "type": "tool_call",
            }],
        )
    return {'messages':[result]}