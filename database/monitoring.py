from datetime import datetime

from mysql.connector import Error


class MonitoringRepository:
    def __init__(self, connection):
        self.connection = connection
        self._peak_load = (0, "N/A")

    def snapshot(self):
        active_connections = self._fetch_status_value("Threads_connected")
        questions = self._fetch_status_value("Questions")
        uptime = self._fetch_status_value("Uptime")
        queries = self._fetch_processlist()

        average_query_time = self._fetch_average_query_time()
        queries_per_minute = questions / (uptime / 60) if uptime else 0
        active_query_count = len(queries)
        current_hour = datetime.now().hour
        if active_query_count > self._peak_load[0]:
            self._peak_load = (
                active_query_count,
                f"{current_hour:02d}:00–{(current_hour + 1) % 24:02d}:00",
            )

        return {
            "active_connections": active_connections,
            "active_queries": active_query_count,
            "queries_per_minute": queries_per_minute,
            "average_query_time": average_query_time,
            "peak_load": self._peak_load[1],
            "queries": queries,
        }

    def _fetch_status_value(self, name):
        with self.connection.cursor() as cursor:
            cursor.execute("SHOW GLOBAL STATUS LIKE %s", (name,))
            row = cursor.fetchone()
        return int(row[1]) if row else 0

    def _fetch_processlist(self):
        with self.connection.cursor(dictionary=True) as cursor:
            cursor.execute("SHOW FULL PROCESSLIST")
            rows = cursor.fetchall()

        return [
            {
                "query": (row.get("Info") or "").strip(),
                "time": f"{int(row.get('Time') or 0):.2f} s",
                "status": row.get("Command") or "Unknown",
            }
            for row in rows
            if row.get("Command") != "Sleep" and row.get("Info")
        ]

    def _fetch_average_query_time(self):
        query = """
            SELECT SUM(AVG_TIMER_WAIT) / SUM(COUNT_STAR) / 1000000000000
            FROM performance_schema.events_statements_summary_by_digest
            WHERE COUNT_STAR > 0
        """
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query)
                row = cursor.fetchone()
            return float(row[0]) if row and row[0] is not None else None
        except Error:
            return None