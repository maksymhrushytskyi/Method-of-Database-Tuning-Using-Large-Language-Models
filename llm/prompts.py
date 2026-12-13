def tuning_prompt(sql, schema, indexes, plan, execution_time):
    return f"""
You are a MySQL query optimization assistant.
Analyze the query using the supplied schema and execution plan.
Do not invent tables or columns. Recommend an index only when justified.
Return exactly these labels:
Problem:
Recommendation:
Suggested SQL:
Explanation:

SQL:
{sql}

Database schema:
{schema}

Indexes:
{indexes}

Execution plan:
{plan}

Execution time:
{execution_time:.4f} seconds
"""
