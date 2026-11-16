from typing_extensions import TypedDict, Annotated
from langchain.messages import AnyMessage
import operator


class State(TypedDict):
    messages: Annotated[list[AnyMessage], operator.add]
    table_schema: str
    query: str
    result_id: Annotated[list[str], operator.add]
    query_error: str
    visual: Annotated[list[dict], operator.add]
    query_result: list[dict]
    