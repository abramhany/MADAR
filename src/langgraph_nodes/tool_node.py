from tools import get_table_schema,sql_db_query,tables_name,generate_visualization_config , summarize_query_result

from storage.result import save_result
from langchain.messages import ToolMessage

TOOLS = [sql_db_query,get_table_schema,tables_name,generate_visualization_config]

TOOLS_NAME = {tool.name: tool for tool in TOOLS}
def tools_node(state: dict):
    msgs = []
    update = {}
    last_msg = state["messages"][-1]
    print(f"\n--- ENTERING tools_node. Tool calls: {last_msg.tool_calls} ---")

    for call in last_msg.tool_calls:
        name, args, cid = call["name"], call["args"], call["id"]

        if name not in TOOLS_NAME:
            result = {"ok": False, "error": f"Unknown tool: {name}"}
            update["query_error"] = result["error"]
        else:
            try:
                if name == "generate_visualization_config":
                    # Inject state manually since we are using a custom tools_node
                    result = TOOLS_NAME[name].invoke({"state": {**state, **update}})
                else:
                    result = TOOLS_NAME[name].invoke(args)
            except Exception as e:
                result = {"ok": False, "error": f"{name} failed: {e}"}
                update["query_error"] = result["error"]

        if name == "get_table_schema":
            update["table_schema"] = str(result)

        elif name == "sql_db_query":
            update["query"] = (
                args.get("query") or args.get("sql_query") or str(args)
                if isinstance(args, dict)
                else str(args)
            )

            # Check if the query succeeded (returned rows) vs failed/blocked (returned error str or dict)
            if isinstance(result, str) or (isinstance(result, dict) and ("error" in result or "ok" in result)):
                update["query_error"] = str(result)
            else:
                rows = result if isinstance(result, list) else [result]
                update["query_result"] = rows

                if len(rows) > 30:
                    saved_id = save_result(rows)
                    update["result_id"] = saved_id if isinstance(saved_id, list) else [str(saved_id)]

                result_summary = summarize_query_result(rows)
                preview_rows = rows[:10]
                result = f"{preview_rows}\n\n{result_summary}" if result_summary else str(preview_rows)
        elif name == "generate_visualization_config":
            if isinstance(result, dict) and "error" not in result and "ok" not in result:
                # Safe for `operator.add` (list of dicts)
                update["visual"] = [result]
                msgs.append(
                    ToolMessage(
                        content=f"SUCCESS: Visualization config saved: {result}. Do NOT call any more tools; write your final response now.",
                        tool_call_id=cid,
                        name=name,
                    )
                )
                continue
            else:
                # Route errors to `query_error` (str) so `visual` never gets a string or error dict
                update["query_error"] = str(result)
                msgs.append(
                    ToolMessage(
                        content=f"Visualization failed ({result}). Do NOT retry this tool; summarize the SQL results for the user now.",
                        tool_call_id=cid,
                        name=name,
                    )
                )
                continue

        msgs.append(ToolMessage(content=str(result), tool_call_id=cid, name=name))

    print(f"--- EXITING tools_node. Updating state with keys: {list(update.keys())} ---\n")
    return {"messages": msgs, **update}