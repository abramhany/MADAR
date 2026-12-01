from langchain.messages import HumanMessage
from langgraph_nodes.graph_compiled import GRAPH
messages = [HumanMessage(
    content="Which departments have the highest revenue?"
)]
result = GRAPH.invoke({"messages": messages})
print(result["messages"][-1].content)