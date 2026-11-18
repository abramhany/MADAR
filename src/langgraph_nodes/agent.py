from agents.llm import AGENT_LLM

from langchain.messages import SystemMessage
from prompts.systemprompt import system_prompt
from tools import get_table_schema,sql_db_query,tables_name,generate_visualization_config


TOOLS = [sql_db_query,get_table_schema,tables_name,generate_visualization_config]

TOOLS_NAME = {tool.name: tool for tool in TOOLS}
llm_with_tools = AGENT_LLM.bind_tools(TOOLS)

def agent(state: dict):
    result = llm_with_tools.invoke([SystemMessage(content=system_prompt)]+state['messages'])
    return {'messages':[result]}