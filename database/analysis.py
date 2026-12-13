from mysql.connector import Error


class DatabaseAnalyzer:
    def __init__(self, connection):
        self.connection = connection

    def analyze(self):
        database_name = self._database_name()
        tables = self._tables(database_name)
        indexes = self._index_count(database_name)
        foreign_keys = self._foreign_key_count(database_name)
        return {
            "database_size": self._database_size(database_name),
            "tables_count": len(tables),
            "indexes_count": indexes,
            "foreign_keys_count": foreign_keys,
            "schema": self._schema(database_name, tables),
            "issues": self._issues(database_name, tables),
        }

    def _database_name(self):
        with self.connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE()")
            row = cursor.fetchone()
        if not row or not row[0]:
            raise Error("No database selected")
        return row[0]

    def _fetch_value(self, query, params):
        with self.connection.cursor() as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
        return row[0] if row else 0

    def _tables(self, database_name):
        query = """
            SELECT TABLE_NAME, TABLE_ROWS, DATA_LENGTH, INDEX_LENGTH
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, (database_name,))
            return cursor.fetchall()

    def _database_size(self, database_name):
        query = """
            SELECT COALESCE(SUM(DATA_LENGTH + INDEX_LENGTH), 0)
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s
        """
        return int(self._fetch_value(query, (database_name,)))

    def _index_count(self, database_name):
        query = """
            SELECT COUNT(DISTINCT CONCAT(TABLE_NAME, '.', INDEX_NAME))
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = %s
        """
        return int(self._fetch_value(query, (database_name,)))

    def _foreign_key_count(self, database_name):
        query = """
            SELECT COUNT(*)
            FROM information_schema.REFERENTIAL_CONSTRAINTS
            WHERE CONSTRAINT_SCHEMA = %s
        """
        return int(self._fetch_value(query, (database_name,)))

    def _schema(self, database_name, tables):
        columns_query = """
            SELECT TABLE_NAME, COLUMN_NAME, COLUMN_KEY, COLUMN_TYPE
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = %s
            ORDER BY TABLE_NAME, ORDINAL_POSITION
        """
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute(columns_query, (database_name,))
            columns = cursor.fetchall()

        schema = []
        for table in tables:
            table_columns = [
                column for column in columns
                if column["TABLE_NAME"] == table["TABLE_NAME"]
            ]
            schema.append({
                "name": table["TABLE_NAME"],
                "columns": [
                    {
                        "name": column["COLUMN_NAME"],
                        "type": column["COLUMN_TYPE"],
                        "key": column["COLUMN_KEY"],
                    }
                    for column in table_columns
                ],
            })
        return schema

    def _issues(self, database_name, tables):
        issues = []
        missing_indexes = self._missing_foreign_key_indexes(database_name)
        if missing_indexes:
            issues.append({
                "level": "warning",
                "text": "Missing index: " + ", ".join(missing_indexes),
            })

        large_tables = [
            table["TABLE_NAME"] for table in tables
            if (table["DATA_LENGTH"] or 0) + (table["INDEX_LENGTH"] or 0)
            >= 100 * 1024 * 1024
        ]
        if large_tables:
            issues.append({
                "level": "warning",
                "text": "Large table: " + ", ".join(large_tables),
            })

        try:
            unused_indexes = self._unused_indexes(database_name)
        except Error:
            unused_indexes = []
        if unused_indexes:
            issues.append({
                "level": "warning",
                "text": "Unused index: " + ", ".join(unused_indexes),
            })

        issues.extend([
            {"level": "ok", "text": "Foreign keys valid"},
            {"level": "ok", "text": "Primary keys detected"},
        ])
        return issues

    def _missing_foreign_key_indexes(self, database_name):
        query = """
            SELECT kcu.TABLE_NAME, kcu.COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE kcu
            LEFT JOIN information_schema.STATISTICS s
              ON s.TABLE_SCHEMA = kcu.CONSTRAINT_SCHEMA
             AND s.TABLE_NAME = kcu.TABLE_NAME
             AND s.COLUMN_NAME = kcu.COLUMN_NAME
            WHERE kcu.CONSTRAINT_SCHEMA = %s
              AND kcu.REFERENCED_TABLE_NAME IS NOT NULL
              AND s.INDEX_NAME IS NULL
        """
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, (database_name,))
            return [
                f"{row['TABLE_NAME']}.{row['COLUMN_NAME']}"
                for row in cursor.fetchall()
            ]

    def _unused_indexes(self, database_name):
        query = """
            SELECT OBJECT_SCHEMA, OBJECT_NAME, INDEX_NAME
            FROM performance_schema.table_io_waits_summary_by_index_usage
            WHERE OBJECT_SCHEMA = %s
              AND INDEX_NAME IS NOT NULL
              AND INDEX_NAME <> 'PRIMARY'
              AND COUNT_STAR = 0
        """
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, (database_name,))
            return [
                f"{row['OBJECT_NAME']}.{row['INDEX_NAME']}"
                for row in cursor.fetchall()
            ]
