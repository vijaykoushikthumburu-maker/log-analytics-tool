# 📊 Log Monitoring & Incident Analytics Tool

A Python + SQL tool that parses raw application logs, stores them in a relational
database, and surfaces **error trends, recurring root causes, and peak failure
windows** through an interactive dashboard.

> Built to mirror real production-support work: turning noisy log files into
> clear, queryable incident insights.

**🔗 Live demo:** _add your Streamlit Cloud link here after deploying_
**💻 Tech:** Python (pandas, regex) · SQL (SQLite / MySQL-compatible) · Streamlit · Plotly

---

## Features

- **Regex log parser** that extracts timestamp, severity, service and message from each line.
- **Error signatures** – messages that differ only by numbers (e.g. `Order 4821 failed`)
  are grouped so recurring issues stand out.
- **SQL analytics** using `JOIN`, `GROUP BY`, **CTEs** and **window functions**:
  - error counts by service and by owning team (JOIN to a reference table)
  - most frequent recurring errors (CTE)
  - peak failure windows ranked by volume (`RANK() OVER (...)`)
  - hourly event/error trend
- **Interactive dashboard** with KPI cards and charts.

---

## Project structure

```
log-analytics-tool/
├── generate_sample_logs.py   # creates a realistic sample app.log
├── log_parser.py             # regex parsing -> structured records
├── database.py               # schema, loading, and all analytical SQL
├── pipeline.py               # generate -> parse -> load
├── app.py                    # Streamlit dashboard
├── requirements.txt
└── README.md
```

---

## Run it locally

```bash
# 1. (optional) create a virtual environment
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. build the database from sample logs
python pipeline.py

# 4. launch the dashboard
streamlit run app.py
```

The dashboard opens at `http://localhost:8501`.

---

## Deploy a live link (free)

1. Push this folder to a **public GitHub repository**.
2. Go to **share.streamlit.io**, sign in with GitHub, and click **New app**.
3. Select your repo and set the main file to `app.py`.
4. Streamlit installs `requirements.txt` and gives you a public URL — paste that
   URL into the **Live demo** line above and onto your resume.

---

## Using MySQL instead of SQLite

The project uses SQLite so it runs with zero setup. The SQL is standard and runs
on **MySQL 8+** with two small changes:
- swap the `sqlite3` connection in `database.py` for `mysql-connector-python`
- replace `strftime('%Y-%m-%d %H:00', timestamp)` with
  `DATE_FORMAT(timestamp, '%Y-%m-%d %H:00')`

---

## What I learned / can explain

- Writing maintainable regex for semi-structured text
- Relational modelling and loading data into SQL
- Analytical SQL: joins, aggregation, CTEs and window functions
- Building a data dashboard end-to-end with Streamlit
