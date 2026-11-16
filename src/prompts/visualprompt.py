from langchain_core.prompts import ChatPromptTemplate
viz_prompt = ChatPromptTemplate.from_messages([
    ("system", (
        "You are a data visualization expert. Given the user's question, the SQL query, "
        "and a sample of the query result rows, output the structured chart configuration.\n"
        "Rules:\n"
        "1. If the query returned 0 or 1 rows (a single scalar metric), set graph_type='none'.\n"
        "2. If the user requested a specific chart type, use it if the data supports it.\n"
        "3. `x_axis` and `y_axis` MUST exactly match the column names or aliases in the SQL SELECT clause / result keys."
    )),
    ("human", (
        "User Question: {user_question}\n\n"
        "SQL Query:\n```sql\n{sql_query}\n```\n\n"
        "Sample Query Result (first 10 rows):\n{result}"
    ))
])