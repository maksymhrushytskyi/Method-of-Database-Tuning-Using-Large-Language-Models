import re
import time


class QueryAnalyzer:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql):
        sql = self._clean_sql(sql)
        started = time.perf_counter()
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute(sql)
            rows = cursor.fetchall() if cursor.description else []
        return {"sql": sql, "rows": rows, "row_count": len(rows),
                "execution_time": time.perf_counter() - started}

    def example_query(self):
        with self.connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
        if not tables:
            raise ValueError("The selected database does not contain any tables.")
        table_name = tables[0][0]
        return f"SELECT *\nFROM `{table_name}`\nLIMIT 100;"

    def explain(self, sql):
        sql = self._clean_sql(sql)
        try:
            with self.connection.cursor(dictionary=True) as cursor:
                cursor.execute(f"EXPLAIN ANALYZE {sql}")
                plan = cursor.fetchall()
        except Exception:
            with self.connection.cursor(dictionary=True) as cursor:
                cursor.execute(f"EXPLAIN {sql}")
                plan = cursor.fetchall()
        return {"plan": plan,
                "full_scan": any(row.get("type") == "ALL" for row in plan),
                "rows_examined": sum(int(row.get("rows") or 0) for row in plan)}

    @staticmethod
    def _clean_sql(sql):
        cleaned = sql.strip().rstrip(";")
        if not cleaned:
            raise ValueError("SQL query cannot be empty.")
        if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
            raise ValueError("Only SELECT queries can be analyzed and tuned.")
        return cleaned
