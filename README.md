# Method of Database Tuning Using Large Language Models

A desktop application for monitoring, analysing and tuning MySQL databases with the help of a large language model (LLM).
The tool looks at a real query's execution plan, asks an LLM for an index recommendation, and then **checks on the live database whether the recommendation actually makes the query faster** without changing its result.

The project is the practical part of the master's thesis *"Method of Database Tuning Using Large Language Models"* (West Ukrainian National University, 2025–2026).

---

## Features

### Monitoring
Live overview of the MySQL server:
- active connections and currently running queries (`SHOW FULL PROCESSLIST`);
- queries per minute, average query time (from `performance_schema`);
- peak-load hour observed during the session;
- manual refresh.

### Database analysis
Structural overview of the selected database:
- database size, number of tables, indexes and foreign keys;
- schema tree (tables → columns, types, PK / INDEX / UNIQUE keys);
- automatic detection of potential issues:
  - foreign-key columns without an index,
  - large tables (≥ 100 MB),
  - unused indexes (from `performance_schema`).

### SQL tuning with an LLM
A four-step workflow for a single `SELECT` / `WITH` query:

| Step | What happens |
|---|---|
| **Execute Query** | Runs the query, shows the rows and the execution time. |
| **Analyze** | Runs `EXPLAIN ANALYZE` (falls back to `EXPLAIN`), shows access types, rows examined and flags full table scans. |
| **Tune** | Sends the query, schema, indexes, execution plan and timing to the LLM. The model answers in a fixed format: *Problem / Recommendation / Suggested SQL / Explanation*. |
| **Test Optimization** | Temporarily creates the suggested index, re-runs the query, compares execution time **and** result sets, then drops the index again. The optimization is marked *SUCCESSFUL* only if results are identical and the query got faster. |

## How the tuning method works

```
SQL query
   │
   ├─► execute ─────────────► execution time, rows
   ├─► EXPLAIN (ANALYZE) ───► execution plan, full-scan detection
   ├─► information_schema ──► schema, indexes
   │
   ▼
Prompt to LLM  (structured: Problem / Recommendation / Suggested SQL / Explanation)
   │
   ▼
Parser  ─► extracts a CREATE [UNIQUE] INDEX statement
   │
   ▼
Validator
   ├─ run query (before)
   ├─ CREATE INDEX
   ├─ run query (after)
   ├─ compare result sets + execution time
   └─ DROP INDEX  (always, even on error)
```

The key idea: the LLM only **proposes** a change; the decision is based on a measured before/after comparison on the real data, so hallucinated or useless suggestions are rejected.

## Tech stack

- **Python 3** (developed on 3.14)
- **PySide6** (Qt for Python) — desktop UI
- **MySQL** + `mysql-connector-python`
- **g4f** — client used to access the LLM
- `information_schema`, `performance_schema`, `EXPLAIN ANALYZE` (MySQL 8.0.18+)

## Project structure

```
├── main.py                  # entry point, opens the connection window
├── database/
│   ├── connection.py        # MySQL connection
│   ├── monitoring.py        # server metrics and active queries
│   └── analysis.py          # schema, sizes, issue detection
├── tuning/
│   ├── query_analyzer.py    # execution, timing, EXPLAIN
│   ├── query_optimizer.py   # builds the prompt and calls the LLM
│   └── validator.py         # before/after test of the suggested index
├── llm/
│   ├── client.py            # LLM client
│   ├── prompts.py           # tuning prompt template
│   └── parser.py            # parses the LLM answer, extracts SQL
├── ui/
│   ├── login_window.py      # database connection form
│   ├── main_window.py       # navigation between pages
│   ├── monitoring/          # Monitoring page
│   ├── analysis/            # Analysis page
│   └── tuning/              # SQL Tuning page
├── models/, utils/, config/ # reserved for further development
└── docs/                    # thesis appendix
```

## Getting started

### 1. Requirements
- Python 3.10 or newer
- A running MySQL 8.0+ server with a database to analyse

### 2. Install

```bash
git clone https://github.com/maksymhrushytskyi/Method-of-Database-Tuning-Using-Large-Language-Models.git
cd Method-of-Database-Tuning-Using-Large-Language-Models

python -m venv venv
# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Run

```bash
python main.py
```

Enter host, port (usually `3306`), user, password and database name, then click **Connect**.

### Database permissions
For all features the MySQL user needs:
- `SELECT` on the analysed database;
- `PROCESS` — to see other sessions' queries in Monitoring;
- `SELECT` on `performance_schema` — for average query time and unused indexes;
- `INDEX` — for **Test Optimization**.

Without some of these privileges the corresponding metrics show `N/A`, the rest of the app keeps working.

## ⚠️ Important

**Test Optimization creates a real index on the connected database** (and drops it right after the test). On large tables building an index can take time and lock writes. Use a test or staging copy of the database, not production.

Only `SELECT` and `WITH` queries are accepted, so the tuning page cannot modify data.

## Limitations and future work

- The LLM is currently asked only for index recommendations (`CREATE INDEX`); query rewriting is planned.
- Execution time is measured from a single run, so very fast queries can show noisy results.
- Monitoring uses manual refresh; automatic refresh and history charts are planned.
- Modules in `models/`, `utils/`, `config/` and some files in `database/` are placeholders for the next iterations (lock analysis, index management, configuration).

## Author

**Maksym Hrushytskyi**
Master's student, West Ukrainian National University
GitHub: [@maksymhrushytskyi](https://github.com/maksymhrushytskyi)
