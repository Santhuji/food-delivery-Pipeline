# Food Delivery Analytics

An end-to-end analytics project for a food-delivery business: synthetic data
generation, a validated ETL pipeline, a PostgreSQL analytics view, and a
Streamlit dashboard.

## What changed in this version

The refactor addresses the review findings and adds the three visible
functional requirements.

### Functional requirements

| ID | Requirement | Where it is implemented |
|---|---|---|
| FR-01 | Top brand for the current month, with net sales and units | **Key Insights** tab. Defaults to the current month when data exists and falls back to the latest available month with an explicit label. Also lists the top five brands for that month. |
| FR-02 | Best-selling product by units for week, month and year, with net sales | **Key Insights** tab. All three periods are shown side by side. Ties are broken by net sales, then product name. |
| FR-03 | Top five products by net sales for a year, with a monthly trend for each | **Key Insights** tab. The year is selectable, the top five are ranked, and a multi-line monthly chart shows each product. |

Each panel is backed by its own SQL aggregate, so additional requirement
panels can be added without changing the ETL or the main filtered-data query.

### Code-quality fixes

- **One loader.** `src/load_data.py` was deleted. `src/pipeline.py` is the only
  loader and uses `executemany`.
- **One column contract.** `src/config.py` owns every table's column list. The
  INSERT statements, validation and loader all derive from it.
- **One cancellation rule.** `sql/analytics.sql` excludes cancelled orders at
  the view level. The dashboard no longer repeats
  `WHERE order_status <> 'cancelled'`.
- **SQL-side filtering.** Sidebar date, category and brand filters are passed
  to PostgreSQL. The dashboard no longer downloads the whole view and filters
  it in pandas.
- **No dead validation script.** `src/validate.py` is now a real module called
  by the pipeline, with named thresholds and no import-time work. It can also
  be run on its own with `python -m src.validate`.
- **Shared period logic.** `dashboard/transforms.py` owns period bounds,
  labels and trend grouping so every tab labels periods the same way.
- **No `sys.path` hacks.** `src/` and `dashboard/` are packages. The project is
  installed in editable mode, and `run.py` launches Streamlit from the root.
- **No string hacks.** Period headings come from a lookup table instead of
  `f"{grain}ly Report".replace(...)`.
- **Separated I/O.** `transform_data()` no longer writes CSV files; the
  explicit `write_processed_data()` step does.
- **Logging.** ETL modules use `logging` instead of `print`.
- **Warnings fixed.** Text-column detection uses
  `select_dtypes(include=["object", "str"])`, and dashboard reads use a
  SQLAlchemy engine instead of a raw psycopg2 connection.
- **Ruff and tests.** `ruff check .` passes, and `pytest` covers the period
  helpers, schema contract and validation rules.

## Project layout

```
food-delivery-analytics/
├── dashboard/
│   ├── app.py          # Streamlit UI
│   ├── queries.py      # parameterised read-only SQL
│   └── transforms.py   # pure period/trend helpers
├── data/
│   ├── raw/            # generated source CSVs (git-ignored)
│   └── processed/      # cleaned CSVs (git-ignored)
├── sql/
│   └── analytics.sql   # order_item_metrics view + business rules
├── src/
│   ├── config.py       # paths and the single column contract
│   ├── database.py     # psycopg2 cursor + SQLAlchemy engine
│   ├── generate_data.py
│   ├── init_db.py      # applies schema.sql and analytics.sql
│   ├── pipeline.py     # extract → transform → validate → write → load
│   ├── schema.sql
│   └── validate.py
├── tests/
├── pyproject.toml
├── requirements.txt
└── run.py              # launch the dashboard from the project root
```

## Setup

1. Create and activate a virtual environment.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

2. Install dependencies and the local package.

   ```powershell
   pip install -r requirements.txt
   pip install -e .
   ```

3. Create `.env` in the project root:

   ```dotenv
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=food_delivery_analytics
   DB_USER=postgres
   DB_PASSWORD=your-password
   ```

4. Create the database if it does not exist, then apply the schema and view.

   ```powershell
   python -m src.init_db
   ```

5. Generate data and run the ETL pipeline.

   ```powershell
   python -m src.generate_data
   python -m src.pipeline
   ```

   The generator uses `SEED = 42` and ends at today's date by default so the
   current-week/month/year views have data. Set `DATA_END_DATE=YYYY-MM-DD` to
   create a fixed snapshot instead.

6. Launch the dashboard.

   ```powershell
   python run.py
   ```

   After `pip install -e .`, `streamlit run dashboard/app.py` also works.

## Business rules

These live in `sql/analytics.sql` so every consumer sees the same numbers:

- **Cancelled orders are excluded** from `order_item_metrics`.
- **Net sales** = gross sales − discount − refund, floored at zero.
- **Units sold** count only delivered orders.
- **Product cost** is recognised only for delivered orders.
- **Product profit** is net sales minus delivered product cost. Returned
  orders keep their refund-adjusted revenue and carry no product cost.
- **The loader** checks the target database name before running
  `TRUNCATE ... RESTART IDENTITY CASCADE`. `RESTART IDENTITY` resets
  sequences; `CASCADE` also clears child tables, which is intentional for a
  full refresh.
- **Validation stops the pipeline** before the destructive load.

## Quality checks

```powershell
ruff check .
ruff format --check .
pytest
```

## Notes

- The dashboard queries explicit columns and pushes date/category/brand
  filters into PostgreSQL. The view and table indexes support those filters.
- `order_item_metrics` is created by `python -m src.init_db`. Re-run it after
  editing `sql/analytics.sql`.
- The data generator's default end date is today. Set `DATA_END_DATE` when a
  reproducible historical snapshot is needed.
