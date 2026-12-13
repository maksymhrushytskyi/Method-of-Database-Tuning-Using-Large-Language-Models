# ДОДАТОК А

## Фрагменти програмного коду підсистеми аналізу та оптимізації SQL-запитів

У додатку наведено основні фрагменти програмної реалізації підсистеми, що аналізує SQL-запит, формує рекомендацію щодо його оптимізації за допомогою великої мовної моделі та перевіряє результат запропонованої оптимізації. Фрагменти відповідають модулям проєкту; їхній порядок відображає послідовність обробки запиту.

### А.1 Аналіз і виконання SQL-запиту

Наведений клас обмежує аналіз запитами `SELECT` і `WITH`, вимірює час виконання та отримує план виконання запиту.

**Лістинг А.1 — Модуль `tuning/query_analyzer.py`**

```python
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
```

### А.2 Формування запиту до мовної моделі

Функція готує вхідний текст для моделі: початковий SQL-запит, структуру бази даних, індекси, план виконання та виміряний час.

**Лістинг А.2 — Модуль `llm/prompts.py`**

```python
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
```

### А.3 Отримання та розбір рекомендації

Клієнт передає сформований запит мовній моделі та повертає її текстову відповідь. Парсер виділяє з відповіді проблему, рекомендацію, SQL-команду й пояснення.

**Лістинг А.3 — Модуль `llm/client.py`**

```python
from g4f.client import Client


class LLMClient:
    def __init__(self):
        self.client = Client()

    def complete(self, prompt):
        response = self.client.chat.completions.create(
            model="auto",
            messages=[{"role": "user", "content": prompt}],
            web_search=False,
        )
        content = response.choices[0].message.content
        if not content:
            raise RuntimeError("The LLM returned an empty response.")
        return content.strip()
```

**Лістинг А.4 — Модуль `llm/parser.py`**

```python
import re


def parse_tuning_response(text):
    fields = {}
    labels = ("Problem", "Recommendation", "Suggested SQL", "Explanation")
    for index, label in enumerate(labels):
        next_labels = "|".join(re.escape(item) for item in labels[index + 1:])
        pattern = rf"{re.escape(label)}\s*:\s*(.*?)(?=\n(?:{next_labels})\s*:|$)"
        match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
        fields[label.lower().replace(" ", "_")] = (
            match.group(1).strip() if match else ""
        )
    fields["sql"] = _extract_sql(fields.get("suggested_sql", "") or text)
    if not fields["problem"] and not fields["recommendation"]:
        raise ValueError("The LLM response has no tuning recommendation.")
    return fields


def _extract_sql(text):
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", text, re.IGNORECASE | re.DOTALL)
    candidate = fenced.group(1).strip() if fenced else text.strip()
    statement = re.search(
        r"CREATE\s+(?:UNIQUE\s+)?INDEX\b.*?;",
        candidate,
        re.IGNORECASE | re.DOTALL,
    )
    return statement.group(0).strip() if statement else ""
```

### А.4 Керування формуванням рекомендації

Клас об’єднує підготовку запиту, виклик мовної моделі та розбір відповіді в один метод.

**Лістинг А.5 — Модуль `tuning/query_optimizer.py`**

```python
from llm.client import LLMClient
from llm.parser import parse_tuning_response
from llm.prompts import tuning_prompt


class QueryOptimizer:
    def __init__(self, connection):
        self.connection = connection
        self.client = LLMClient()

    def suggest(self, sql, schema, indexes, plan, execution):
        prompt = tuning_prompt(sql, schema, indexes, plan, execution)
        text = self.client.complete(prompt)
        parsed = parse_tuning_response(text)
        parsed["text"] = text
        parsed["suggested_sql"] = parsed["sql"]
        return parsed
```

### А.5 Перевірка запропонованої оптимізації

Перед і після виконання запропонованої команди порівнюються результати SQL-запиту та час виконання. У блоці `finally` видаляється створений індекс, якщо його назву вдалося визначити з команди.

**Лістинг А.6 — Модуль `tuning/validator.py`**

```python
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
```
