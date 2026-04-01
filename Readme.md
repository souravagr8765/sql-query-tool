# run_query.py

A lightweight Python CLI tool to run SQL queries — from a raw string or a `.sql` file — against **local or remote databases**, including cloud-hosted Postgres providers like [Neon](https://neon.tech) and [Nhost](https://nhost.io).

---

## Supported Databases

| Database | Driver | Connection String Prefix |
|---|---|---|
| PostgreSQL (local) | `psycopg2` | `postgresql://` |
| PostgreSQL (Neon, Nhost, Supabase, etc.) | `psycopg2` | `postgresql://` or `postgres://` |
| SQLite | built-in | `sqlite:///` |
| MySQL / MariaDB | `pymysql` | `mysql+pymysql://` |

---

## Requirements

**Python 3.8+** is required.

Install the core dependency:

```bash
pip install sqlalchemy
```

Install the driver for your database:

```bash
# PostgreSQL (local or cloud)
pip install psycopg2-binary

# MySQL / MariaDB
pip install pymysql
```

Install `tabulate` for prettier terminal output (optional but recommended):

```bash
pip install tabulate
```

Or install everything at once:

```bash
pip install sqlalchemy psycopg2-binary pymysql tabulate
```

---

## CLI Arguments

| Argument | Short | Required | Description |
|---|---|---|---|
| `--conn` | `-c` | ✅ | Database connection string |
| `--sql` | `-s` | ✴️ | Raw SQL string to execute |
| `--file` | `-f` | ✴️ | Path to a `.sql` file to execute |
| `--output` | `-o` | ❌ | Save SELECT results to a CSV file |
| `--no-ssl` | | ❌ | Disable auto SSL for remote PostgreSQL |

> ✴️ You must provide either `--sql` or `--file`, but not both.

---

## Usage Examples

### 1. Raw SQL string — PostgreSQL (local)

```bash
python run_query.py \
  --conn "postgresql://myuser:mypassword@localhost:5432/mydb" \
  --sql "SELECT * FROM users LIMIT 10"
```

---

### 2. SQL from a file — PostgreSQL (local)

```bash
python run_query.py \
  --conn "postgresql://myuser:mypassword@localhost:5432/mydb" \
  --file query.sql
```

---

### 3. Neon (serverless PostgreSQL)

Get your connection string from the Neon dashboard → **Connection Details**.

```bash
python run_query.py \
  --conn "postgresql://alice:secret@ep-cool-rain-123456.us-east-2.aws.neon.tech/neondb" \
  --sql "SELECT id, email FROM users WHERE active = true"
```

> SSL (`sslmode=require`) is added automatically for remote PostgreSQL hosts.

Run a `.sql` file against Neon:

```bash
python run_query.py \
  --conn "postgresql://alice:secret@ep-cool-rain-123456.us-east-2.aws.neon.tech/neondb" \
  --file reports/monthly_summary.sql
```

---

### 4. Nhost (PostgreSQL)

Get your connection string from the Nhost dashboard → **Database** → **Connection String**.

```bash
python run_query.py \
  --conn "postgresql://postgres:adminpassword@db.abc123.nhost.run:5432/postgres" \
  --sql "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
```

---

### 5. Supabase (PostgreSQL)

Use the **URI** from Supabase → **Project Settings** → **Database** → **Connection string**.

```bash
python run_query.py \
  --conn "postgresql://postgres:yourpassword@db.xxxxxxxxxxxx.supabase.co:5432/postgres" \
  --file migrations/seed.sql
```

---

### 6. SQLite — local file

```bash
python run_query.py \
  --conn "sqlite:///app.db" \
  --sql "SELECT * FROM products ORDER BY price DESC LIMIT 5"
```

Absolute path:

```bash
python run_query.py \
  --conn "sqlite:////home/user/data/local.db" \
  --sql "SELECT name FROM sqlite_master WHERE type='table'"
```

---

### 7. MySQL / MariaDB

```bash
python run_query.py \
  --conn "mysql+pymysql://root:mypassword@localhost:3306/shop" \
  --sql "SELECT * FROM orders WHERE status = 'pending'"
```

From a file:

```bash
python run_query.py \
  --conn "mysql+pymysql://root:mypassword@localhost:3306/shop" \
  --file queries/weekly_report.sql
```

---

### 8. Save results to CSV

Append `--output <filename.csv>` to any command to export SELECT results:

```bash
python run_query.py \
  --conn "postgresql://alice:secret@ep-cool-rain-123456.us-east-2.aws.neon.tech/neondb" \
  --sql "SELECT * FROM orders WHERE created_at > '2024-01-01'" \
  --output orders_2024.csv
```

Works with SQLite too:

```bash
python run_query.py \
  --conn "sqlite:///app.db" \
  --sql "SELECT * FROM logs" \
  --output logs_export.csv
```

---

### 9. Multiple statements in one file

Statements separated by `;` in a `.sql` file are all executed in sequence:

```sql
-- schema.sql
INSERT INTO categories (name) VALUES ('Electronics');
INSERT INTO categories (name) VALUES ('Books');
SELECT * FROM categories;
```

```bash
python run_query.py \
  --conn "sqlite:///app.db" \
  --file schema.sql
```

DML statements (INSERT, UPDATE, DELETE) will print the number of affected rows, and SELECT statements will display a results table.

---

### 10. Disable SSL (local or dev Postgres)

If you're running Postgres locally or in a container without SSL:

```bash
python run_query.py \
  --conn "postgresql://myuser:mypassword@localhost:5432/mydb" \
  --sql "SELECT version()" \
  --no-ssl
```

---

### 11. Short flags

All flags have short aliases for quick use:

```bash
python run_query.py \
  -c "sqlite:///app.db" \
  -s "SELECT count(*) FROM users" \
  -o count.csv
```

---

## Connection String Reference

```
postgresql://[user]:[password]@[host]:[port]/[database]
postgres://[user]:[password]@[host]:[port]/[database]   ← also accepted

sqlite:///relative/path/to/file.db
sqlite:////absolute/path/to/file.db                     ← note 4 slashes

mysql+pymysql://[user]:[password]@[host]:[port]/[database]
```

---

## How It Works

- Uses **SQLAlchemy** as the database abstraction layer — no vendor lock-in.
- Automatically appends `sslmode=require` for remote PostgreSQL connections (Neon, Nhost, Supabase, etc.). Use `--no-ssl` to suppress this.
- Normalizes `postgres://` → `postgresql://` automatically.
- Splits multi-statement SQL files on `;` and runs each statement in order within a single connection.
- SELECT results are printed as a formatted table (uses `tabulate` if installed, falls back to plain aligned text).
- DML results (INSERT / UPDATE / DELETE) report the number of affected rows.
- CSV export writes all SELECT results to a file with headers.

---
