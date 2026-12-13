import re


class OptimizationValidator:
    def __init__(self, connection, analyzer):
        self.connection = connection
        self.analyzer = analyzer

    def test(self, sql, optimization_sql):
        if not optimization_sql.upper().startswith("CREATE"):
            raise ValueError("The LLM did not return executable CREATE INDEX SQL.")
        before = self.analyzer.execute(sql)
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(optimization_sql)
            after = self.analyzer.execute(sql)
            equivalent = before["rows"] == after["rows"]
            improvement = ((before["execution_time"] - after["execution_time"])
                           / before["execution_time"] * 100
                           if before["execution_time"] else 0)
            return {"before": before, "after": after, "equivalent": equivalent,
                    "improvement": improvement,
                    "successful": equivalent and improvement > 0}
        finally:
            match = re.search(
                r"CREATE\s+(?:UNIQUE\s+)?INDEX\s+`?([\w-]+)`?\s+ON\s+`?([\w-]+)`?",
                optimization_sql, re.IGNORECASE,
            )
            if match:
                with self.connection.cursor() as cursor:
                    cursor.execute(
                        f"DROP INDEX `{match.group(1)}` ON `{match.group(2)}`"
                    )
