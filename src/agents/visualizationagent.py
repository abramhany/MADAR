from typing import Annotated
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langgraph.prebuilt import InjectedState
from schema.chartconfig import ChartConfig
from prompts.visualprompt import viz_prompt
from langchain.tools import tool
import os
from dotenv import load_dotenv
load_dotenv()
LLM_API = os.getenv("LLM_API")
viz_llm = ChatGroq(
    api_key=LLM_API,
    model="openai/gpt-oss-120b",
    temperature=0
)

structured_viz_llm = viz_llm.with_structured_output(ChartConfig)




viz_agent = viz_prompt | structured_viz_llm


@tool
def generate_visualization_config(
    state: Annotated[dict, InjectedState],
) -> dict:
    """
    Call this tool when the user asks to visualize, plot, chart, or graph the data.
    Takes NO arguments; automatically reads the user question, SQL query, and query result from state.
    """
    user_question = next(
        (m.content for m in reversed(state.get("messages", [])) if isinstance(m, HumanMessage)),
        ""
    )
    sql_query = state.get("query", "")
    query_result = state.get("query_result", [])

    if not user_question or not sql_query or not query_result:
        return {
            "error": "Missing query or query_result in state. Run sql_db_query first."
        }

    # Pass only the first 10 rows to keep tokens low while giving exact keys & data shapes
    sample_rows = query_result[:10] if isinstance(query_result, list) else query_result

    last_err = None
    for _ in range(3):
        try:
            response: ChartConfig = viz_agent.invoke({
                "user_question": str(user_question),
                "sql_query": str(sql_query),
                "result": str(sample_rows),
            })
            return response.model_dump()
        except Exception as e:
            last_err = str(e)

    return {"error": f"Visualization failed after 3 attempts: {last_err}"}