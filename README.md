# Food Delivery Sales & Profit Analytics

An end-to-end, open-source data engineering project that transforms raw food delivery data into structured, analytics-ready datasets using Python, Pandas, and PostgreSQL. It includes an account-based web storefront that writes real orders into the same PostgreSQL database and a protected Streamlit analytics dashboard. Store owners can copy the project, set their own branding and credentials, and run both apps locally or in production.

## Project Overview

Food delivery businesses generate large volumes of transactional data across customers, orders, products, and order items. Analyzing this data effectively requires a reliable process for extracting, cleaning, validating, transforming, and storing information.

This project implements a local ETL pipeline that processes food delivery datasets, loads structured data into PostgreSQL, and supports business analysis through SQL queries and a protected dashboard. A React ordering app (with a no-build static fallback) uses a FastAPI service for sign-in, self-registration, catalog browsing, and order placement. Analytics reads the same orders immediately, so the storefront and dashboard never need separate databases.

## Key Features

- **ETL Pipeline:** Extracts raw CSV data, validates it, and safely refreshes PostgreSQL.
- **Data Validation:** Checks keys, relationships, status values, numeric ranges, and minimum volumes before loading.
- **Relational Database:** Organizes customers, products, variants, customer-specific prices, delivery agents, orders, order items, app users, and histories into structured tables.
- **Normalized Variants:** Products support `500 g`, `1 kg`, and `2 kg` pack sizes with gram-based analytics.
- **Customer Price History:** Stores customer- and variant-specific prices with effective dates.
- **History Tables:** Tracks status changes, refund updates, and deleted orders/items across refreshes.
- **Database Triggers:** Automatically records status changes, refund updates, and deletes/truncates.
- **SQL Analytics:** A single analytics view owns cancellation, refund, units, cost, and profit rules.
- **Interactive Dashboard:** Streamlit and Plotly show filtered sales, product, brand, customer, and area analysis.
- **Key Insights:** FR-01 top brand, FR-02 best seller, and FR-03 top-five products with trends.
- **Top-Five Trends:** Product and customer trends are available for a selected year.
- **Account-Based Storefront:** Customers can sign in or create an account from the same login screen.
- **Category-First Browsing:** The static storefront opens with image category tiles (including separate **Snacks** and **Staples** tiles), then lists only the chosen category's products.
- **Preferred Weight Selection:** Each product groups its `500 g`, `1 kg`, and `2 kg` variants under one card with a weight selector; **Add** uses the chosen variant.
- **Self-Registration:** New accounts create a `customers` row and an `app_users` row, then sign in automatically.
- **React and No-Build UI:** React source is provided; FastAPI serves a polished static storefront when no build exists.
- **Branding Configuration:** Store name, tagline, currency, and locale come from environment variables and `/api/config`.
- **Unified Role-Based Login:** One sign-in form authenticates customers and admins from `app_users`; customers enter the storefront and admins are handed to the analytics dashboard through a one-time code.
- **Production Guards:** Production startup rejects default secrets and default admin passwords, and disables demo-user seeding.
- **Basic Hardening:** PBKDF2 password hashes, normalized usernames, password strength rules, generic login errors, per-IP auth rate limiting, security headers, and serialized write locks.
- **Web-Order Preservation:** ETL refreshes generated orders only; web-created orders remain in the database and analytics view.
- **Reproducible Workflow:** Uses package modules, parameterised SQL, tests, and documented setup.
- **Open-Source Ready:** Includes a sanitized `.env.example`, MIT `LICENSE`, and one-command local setup instructions.
- **Credential Protection:** Keeps environment variables and local configuration files out of version control.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | ETL, API, and data processing |
| Pandas | Data cleaning and transformation |
| PostgreSQL | Relational database and data storage |
| SQL | Business analytics and aggregations |
| FastAPI | Ordering API and static storefront hosting |
| React | Customer ordering frontend |
| Vite | React development build tooling |
| Uvicorn | ASGI server for the FastAPI service |
| Streamlit | Admin analytics dashboard |
| Plotly | Interactive charts and visualizations |
| pytest | Testing and validation |
| Git and GitHub | Version control |

Node.js is only required to run/build the React source. Without Node.js, the FastAPI service serves an equivalent static storefront from `backend/static/index.html`.

## Architecture

```text
              Raw CSV Datasets
                     |
                     v
            Cleaning & Transformation
                  (Pandas)
                     |
                     v
               Data Validation
                     |
                     v
              PostgreSQL DB
              /        |        \
             v         v         v
      SQL Analytics  FastAPI   Dashboard auth
             |         |         |
             |         v         v
             |   React / static  Streamlit
             |     storefront    dashboard
             v         |
      order_item_metrics view
             ^
             |
      Web orders read by both apps
```

## Project Structure

```text
food-delivery-analytics/
|
├── backend/
│   ├── __init__.py           # Web backend package
│   ├── admin_codes.py        # Single-use admin handoff codes
│   ├── auth.py               # Hashing, role-aware tokens, validation
│   ├── main.py               # FastAPI endpoints and storefront hosting
│   ├── orders.py             # Order total helpers
│   ├── schemas.py            # Request/response models
│   └── static/
│       ├── index.html        # No-build account-based storefront
│       └── media/categories/ # Category tile images (SVG, replaceable)
|
├── dashboard/
│   ├── app.py                # Small Streamlit entry point
│   ├── auth.py               # Admin login gate
│   ├── data.py               # Cached dashboard queries
│   ├── queries.py            # Parameterised read-only SQL
│   ├── sections.py           # Sidebar, tabs, and render functions
│   ├── transforms.py         # Period and trend helpers
│   └── ui.py                 # Formatting helpers
|
├── frontend/
│   ├── package.json          # React and Vite dependencies
│   ├── vite.config.js        # Dev server and API proxy
│   ├── index.html            # React entry document
│   └── src/                  # Login, catalog, cart, orders, and styles
|
├── sql/
│   └── analytics.sql         # Analytics view and business rules
|
├── src/
│   ├── config.py             # Schema and column contract
│   ├── database.py           # PostgreSQL connections and engine
│   ├── generate_data.py      # Synthetic data generation
│   ├── init_db.py            # Applies schema and analytics view
│   ├── pipeline.py           # ETL orchestration and safe loader
│   ├── schema.sql            # Database schema and indexes
│   ├── seed_users.py         # Demo ordering accounts
│   └── validate.py           # Data quality validation
|
├── tests/                    # Data, auth, schema, and web-helper tests
├── .env.example              # Sanitized setup template
├── .env                      # Local environment variables (not committed)
├── .gitignore
├── LICENSE                   # MIT license
├── pyproject.toml
├── requirements.txt
├── run.py                    # Dashboard launcher
└── README.md
```

## Prerequisites

Install the following before running the project:

- Python 3.11 or later
- PostgreSQL
- Git
- Visual Studio Code or another Python editor
- Node.js 18 or later (optional, only for the React build)

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Santhuji/food-delivery-Pipeline.git
cd food-delivery-Pipeline
```

### 2. Create a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use Command Prompt or activate the environment using your preferred Python editor.

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

`requirements.txt` is also available if your deployment workflow prefers a
flat dependency list.

### 4. Configure environment variables

Create a local `.env` file in the project root:

The quickest approach is to copy the tracked template and edit it:

```bash
cp .env.example .env
```

A local development configuration looks like this:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=food_delivery_analytics
DB_USER=your_postgres_username
DB_PASSWORD=your_postgres_password

APP_ENV=development
APP_SECRET_KEY=replace-with-a-long-random-secret
ADMIN_USERNAME=system
ADMIN_PASSWORD=123456
SEED_DEMO_USERS=true
API_BASE_URL=http://127.0.0.1:8000
DASHBOARD_URL=http://127.0.0.1:8501

STORE_NAME=Fresh Basket
STORE_TAGLINE=Fresh food, delivered to your door.
STORE_CURRENCY=INR
STORE_LOCALE=en-IN

FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8000,http://127.0.0.1:8501
VITE_API_URL=http://127.0.0.1:8000
VITE_DASHBOARD_URL=http://127.0.0.1:8501
```

Replace the example database username and password with your local PostgreSQL credentials. `APP_SECRET_KEY` signs role-aware ordering API tokens. `ADMIN_USERNAME` and `ADMIN_PASSWORD` seed the admin row in `app_users`; the same credentials work on both apps. `API_BASE_URL` is where Streamlit verifies login codes, and `DASHBOARD_URL` is where the storefront sends admins. `SEED_DEMO_USERS` controls whether the three demo accounts are inserted/refreshed. Store branding and the dashboard URL are exposed through `/api/config`, so the same backend can be reused by any storefront.

**Security:** Never commit `.env` to GitHub. Keep it listed in `.gitignore` and share only the sanitized `.env.example`. Change the app secret and admin password for any non-local deployment.

### 5. Create the PostgreSQL database

Create a database named `food_delivery_analytics` in PostgreSQL.

For example, using `psql`:

```sql
CREATE DATABASE food_delivery_analytics;
```

Ensure the database connection settings in `.env` match your PostgreSQL configuration.

### 6. Apply the schema, generate data, and run the ETL pipeline

From the project root, execute:

```bash
python -m src.init_db
python -m src.generate_data
python -m src.pipeline
```

The pipeline validates the data and then refreshes PostgreSQL in one transaction. It deletes only generated orders (`order_source = 'etl'`), archives them through row-level `BEFORE DELETE` triggers, and upserts parent dimensions and transactional rows. Web-created orders (`order_source = 'web'`) are preserved, including their items and status history.

The generator can be pinned to a fixed snapshot date when needed:

```bash
DATA_END_DATE=2026-12-17 python -m src.generate_data
```

### 7. Seed demo ordering users (development only)

```bash
python -m src.seed_users
```

This inserts or refreshes the admin account (`ADMIN_USERNAME` / `ADMIN_PASSWORD`) and, when enabled, three demo customer accounts with PBKDF2-hashed passwords. The admin is a normal `app_users` row with `role='admin'` and no `customer_id`, so both apps authenticate against the same source. Demo customers are linked to generated customer IDs for analytics attribution; they are skipped when `SEED_DEMO_USERS=false`, which is the production default.

Real customers do not need this command: the storefront's **Create account** form calls `POST /api/auth/register`, which creates their `customers` row, hashed `app_users` row, and session token in one database transaction.

### 8. Start the FastAPI ordering service

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000> for the storefront. The login screen has **Sign in** and **Create account** tabs. Customer accounts enter the storefront; an admin account signs in through the same form and is redirected to the analytics dashboard with a short-lived one-time code. New customer accounts are signed in automatically. After sign-in, the static storefront shows category tiles first. Click a category such as **Snacks** or **Staples** to see its products, choose a preferred weight from each product card, and add that exact variant to the cart. Cart, checkout, and order history work as before. Interactive API documentation is at <http://127.0.0.1:8000/docs>, the health check is at <http://127.0.0.1:8000/api/health>, and public config (including the dashboard URL) is at <http://127.0.0.1:8000/api/config>.

If `frontend/dist` does not exist, FastAPI serves the no-build static storefront from `backend/static/index.html` and category images from `backend/static/media/categories/`. If a React build exists, FastAPI serves its pages and assets; the category endpoint is still available at `/api/categories` for any frontend that uses it.

### 9. Run the React frontend (optional)

```bash
cd frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The Vite dev server proxies `/api` to `http://localhost:8000`. Set `VITE_API_URL` if the API runs elsewhere, and `VITE_DASHBOARD_URL` to change the Analytics link target.

To build the React app for FastAPI hosting:

```bash
cd frontend
npm run build
```

Restart the Uvicorn process after building so `frontend/dist` is detected.

### 10. Launch the protected analytics dashboard

From the project root:

```bash
python run.py
```

`run.py` binds Streamlit to `127.0.0.1:8501` by default, matching `DASHBOARD_URL`:

```text
http://127.0.0.1:8501
```

Sign in from the storefront with an admin account (`system` / `123456` in local development) to be handed straight to the dashboard. The dashboard also has a fallback form that uses the same backend login endpoint. A **Log out** button appears in the sidebar after sign-in. `APP_ENV=production` refuses to start if the admin password is still `123456`.

## Credentials

| Login | Username | Password | Result |
|---|---|---|---|
| Shared storefront login | `system` | `123456` | Admin is redirected to analytics |
| Shared storefront login | `alice` | `123456` | Customer enters the storefront |
| Shared storefront login | `bob` | `123456` | Customer enters the storefront |
| Shared storefront login | `charlie` | `123456` | Customer enters the storefront |

Customers can also create their own account from the storefront login page. A new username must be 3-50 characters (`A-Z`, `0-9`, `_`, `.`, `-`), and the password must be 8-100 characters with at least one letter and one number. Usernames are normalized to lowercase, so `Store.Owner` and `store.owner` are the same account.

All account passwords are stored as PBKDF2-SHA256 hashes with random salts in `app_users`; plaintext passwords are never logged or stored. Login errors are deliberately generic. The login response carries a signed role claim, and the admin handoff uses a one-time code that expires after 90 seconds and cannot be reused. Streamlit exchanges that code through the backend before granting a session; no bearer token is placed in the URL.

## Ordering API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health check |
| `GET` | `/api/config` | Public store name, tagline, currency, locale, demo flag, and dashboard URL |
| `GET` | `/api/categories` | Category tiles with product counts and image metadata |
| `POST` | `/api/auth/login` | Authenticate customer or admin; admins receive `dashboard_url` and `exchange_code` |
| `POST` | `/api/auth/exchange` | Redeem a one-time admin code for a verified dashboard session |
| `POST` | `/api/auth/register` | Create an account, linked customer, and session token |
| `GET` | `/api/me` | Return the signed-in customer profile |
| `GET` | `/api/catalog` | List purchasable product variants and prices |
| `POST` | `/api/orders` | Save a new order with status `placed` |
| `GET` | `/api/orders` | List the signed-in customer's orders |

Protected endpoints require `Authorization: Bearer <token>` with the `customer` role. Registration returns the same token shape as login and a `201` status. Login responses include `role`, and admin responses include a `dashboard_url` plus a single-use `exchange_code`. Duplicate usernames return `409`; validation failures return `422`; auth attempts are rate limited per client IP. New orders insert into `orders`, `order_items`, and `order_status_history` with `order_source = 'web'` under an advisory transaction lock.

## Production and Open-Source Usage

The defaults are intentionally convenient for a local demo. Before exposing the project to real customers:

1. Set `APP_ENV=production`.
2. Set a long, random `APP_SECRET_KEY` (for example, from a secrets manager). Production startup refuses the default development secret and the `.env.example` placeholder.
3. Set a unique `ADMIN_USERNAME` and strong `ADMIN_PASSWORD`. Production startup refuses the default `123456` admin password.
4. Leave `SEED_DEMO_USERS=false` so public users cannot sign in with demo credentials.
5. Set `STORE_NAME`, `STORE_TAGLINE`, `STORE_CURRENCY`, and `STORE_LOCALE` for your store.
6. Set `API_BASE_URL` and `DASHBOARD_URL` to the internal service addresses used by Streamlit and the storefront redirect.
7. Restrict `FRONTEND_ORIGINS` to the exact domains that host your React build.
8. Run the backend behind HTTPS and a reverse proxy, and keep PostgreSQL on a private network. For a single-domain deployment, prefer secure `HttpOnly` cookies over storing the bearer token in `localStorage`.
9. Build the React app with `npm run build`, or intentionally use the static fallback.
10. Replace the in-memory per-IP auth rate limit and admin-code store with shared Redis-backed versions if you run multiple replicas.
11. Add database backups, monitoring, and a password-reset flow for a full public deployment.

The MIT `LICENSE` allows other stores to clone, customize, and run the project. All business-facing configuration is environment-driven, and analytics/ordering share one schema, so a store only needs one PostgreSQL database.

## Web Orders and Analytics

Web orders and ETL orders share the same tables and the same `order_item_metrics` view. A web order starts with status `placed`:

- Its gross and net sales are included in analytics immediately.
- Its units, product cost, and profit stay zero until the status becomes `delivered`.
- Cancelled orders are excluded from the view.
- A pipeline rerun deletes and archives only ETL orders; web orders and their status history remain.

This lets the ordering frontend and the analytics dashboard operate on one consistent dataset without losing real orders during scheduled refreshes.

## Analytics Use Cases

The dashboard supports:

- **Sales Analysis:** Net sales, orders, units, and profit by day, week, month, or year.
- **Sales Summary:** Net sales and order counts per day and per month for the selected period.
- **Profitability Analysis:** Profit and margin after discounts, refunds, and product cost.
- **Product Performance:** Top products by units and net sales, plus monthly trends.
- **Customer Analysis:** Customer names and top-five customer trends.
- **Brand and Area Analysis:** Sales and profit by brand and delivery area.
- **Data Quality:** Validation before the database is refreshed.

The analytics view owns the business rules, so every tab uses the same numbers.

## Functional Requirements and Acceptance Tests

| Requirement | Acceptance scenario | Expected result |
|---|---|---|
| FR-01 | Sign in to the dashboard, select a reporting period, and open **Key Insights**. | The current month's top brand is shown with net sales and units sold. |
| FR-02 | Open the week, month, and year cards in **Key Insights**. | The best-selling product by units is shown for each period with net sales; ties use net sales then product name. |
| FR-03 | Choose a year in **Key Insights**. | The top five products by net sales appear with monthly trend lines. |
| Customer trend | Choose a year in **Key Insights**. | The top five customers appear by name with monthly net-sales trend lines. |
| Daily/monthly summary | Choose any date range. | Daily and monthly tables both show net sales and distinct order counts. |
| Refund correctness | Add a discount and refund to an order item. | Net sales uses `GREATEST(0, gross - discount - refund)`. |
| Cancellation correctness | Set an order to `cancelled`. | The order is excluded from `order_item_metrics`. |
| Unit/cost correctness | Mark an order `returned`. | Its lines contribute zero units and zero product cost. |
| Variant handling | Inspect an order item with a `2 kg` variant. | The view exposes variant name, grams per unit, and total grams. |
| Price history | Inspect `price_history`. | Each customer/variant has a dated price with a valid effective range. |
| Status history | Change an order status in the database. | `trg_order_status_change` records the new status. |
| Refund history | Update an item's refund twice. | `trg_refund_change` keeps one row per item with the latest refund. |
| Deletion history | Rerun the ETL. | Removed generated orders/items are archived before the refresh. |
| Admin gate | Open the dashboard URL without signing in. | The admin login form is shown; analytics content is hidden. |
| Bad admin login | Enter `system` with a wrong password on either login form. | Access is denied and an error message appears. |
| Unified admin login | Enter `system` / `123456` on the storefront sign-in form. | The browser opens `DASHBOARD_URL` with a one-time code, the code is consumed, the address bar is cleared, and the dashboard loads with **Log out**. |
| One-time admin code | Reuse the `?code=` value from an already opened dashboard URL. | `/api/auth/exchange` returns `401`; the code cannot open a second session. |
| Customer login | Sign in as `alice`, `bob`, or `charlie` with `123456`. | The same endpoint returns `role='customer'` and the storefront loads the catalog and order history. |
| Create account | Open **Create account**, enter a new username, full name, and strong password, then submit. | A `customers` row and hashed `app_users` row are created, and the user is signed in automatically. |
| Duplicate account | Register the same username with different capitalization. | The API returns `409`; the lowercase unique index prevents a duplicate. |
| Weak password | Try to register with `abcdefgh` or mismatched confirmation. | The API returns `422` with a clear validation message. |
| Username normalization | Sign in as `  ALICE  ` with the demo password. | The username is trimmed/lowercased and login succeeds. |
| Branding config | Change `STORE_NAME`, `STORE_CURRENCY`, and `STORE_LOCALE`, then reload the storefront. | `/api/config` returns the new values and the login screen/catalog use them. |
| Auth rate limit | Send more than 12 auth requests from one IP within 60 seconds. | Further attempts return `429` until the window clears. |
| Production guard | Start with `APP_ENV=production`, the default secret, or the default admin password. | Startup fails with an explicit configuration error. |
| Security headers | Inspect any API response headers. | `X-Content-Type-Options`, `X-Frame-Options`, and `Referrer-Policy` are present; API responses are `no-store`. |
| Category browsing | Sign in, view the first catalog screen, then click **Snacks** and **Staples**. | Separate image tiles open separate product lists; all other catalog products are hidden until their tile is clicked. |
| Preferred weight | Open any category card, change **Select weight** from `500 g` to `2 kg`, then click **Add**. | The cart contains the selected variant and its price; cart, checkout, and orders still work as before. |
| Place order | Add a variant, enter a delivery area, and select **Place order**. | A confirmation with the new order number appears and the order shows in **Orders**. |
| Saved order | Inspect `orders`, `order_items`, and `order_status_history` after checkout. | Rows exist with `order_source = 'web'` and status `placed`. |
| Safe ETL refresh | Place a web order, then rerun `python -m src.pipeline`. | The web order survives; generated orders are archived and refreshed. |
| Analytics inclusion | Query `order_item_metrics` for the web order. | Net sales includes it; units/cost/profit are zero until status is `delivered`. |

These scenarios were exercised through the unit tests, the full ETL run, direct PostgreSQL checks, live API calls, and browser smoke tests of both the storefront and the protected dashboard.

## Data Model

The project uses transactional, dimension, history, and archive tables:

| Table | Description |
|---|---|
| `app_users` | Frontend login accounts with hashed passwords and roles |
| `customers` | Customer IDs, names, and addresses |
| `products` | Product names, brands, and categories |
| `product_variants` | Pack sizes such as `500 g`, `1 kg`, and `2 kg`, with grams and costs |
| `delivery_agents` | Delivery-agent dimension joined to each order |
| `price_history` | Customer- and variant-specific prices with effective dates |
| `orders` | Order date, customer, delivery area, agent, status, and source (`etl`/`web`) |
| `order_items` | Variant, quantity, price, discount, refund, and product cost per line |
| `order_status_history` | Initial and subsequent status changes per order |
| `refund_history` | One current refund record per refunded order item |
| `deleted_orders` | Archive of generated orders removed by the safe refresh |
| `deleted_order_items` | Archive of generated items removed by the safe refresh |
| `order_item_metrics` | Analytics view joining dimensions and applying all metric rules |

Relationships support product-variant analysis, customer-specific pricing, delivery-agent reporting, and product-level profitability calculations. The `order_item_metrics` view excludes cancelled orders, reduces net sales by discounts and refunds, and counts units, cost, and profit only for delivered orders.

### Database Triggers

| Trigger | Purpose |
|---|---|
| `trg_order_status_change` | Inserts a status-history row when `orders.order_status` changes. |
| `trg_refund_change` | Upserts one refund-history row when an item's refund changes. |
| `trg_archive_orders` | Copies all orders into `deleted_orders` before `TRUNCATE orders`. |
| `trg_archive_order_items` | Copies all items into `deleted_order_items` before `TRUNCATE order_items`. |
| `trg_archive_orders_delete` | Archives each generated order before a row-level `DELETE`. |
| `trg_archive_order_items_delete` | Archives each generated item before a row-level `DELETE`. |

`TRUNCATE` does not fire row-level `DELETE` triggers, so statement-level `BEFORE TRUNCATE` triggers remain for full-table operations. The safe ETL refresh uses row-level `DELETE` triggers to archive only generated orders while preserving web orders. The refund trigger uses `ON CONFLICT (order_item_id) DO UPDATE` to prevent repeated append rows for the same item.

## Testing and Validation

Run formatting, linting, unit tests, and standalone validation with:

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
python -m src.validate
```

The test suite covers the column contract, loader SQL, generator rules, variants, addresses, refund history, order sources, password hashing, username normalization, password strength, registration validation, order totals, and dataset validation failures. The ETL itself validates 79 data-quality checks before refreshing PostgreSQL, including primary keys, foreign keys, date coverage, statuses, monetary bounds, variant/product consistency, and history rules.

## Data Privacy

- Raw and processed CSV files are kept locally and excluded from the public repository.
- Environment variables and database credentials must not be committed.
- The demo passwords are for local development only; `APP_ENV=production` disables demo seeding and rejects default admin credentials.
- Customer passwords are PBKDF2-hashed; login failures return a generic message and are rate limited per IP.
- Use synthetic or appropriately anonymized data when demonstrating the project publicly.

## Future Enhancements

Potential improvements include:

- Add an admin approval step to move web orders from `placed` to `delivered`.
- Implement GST invoice generation and tax-aware analytics.
- Add MongoDB integration for semi-structured order events.
- Add change data capture and a data lake for raw event storage.
- Add a data mart and separate OLTP/OLAP environments.
- Support huge-data processing with partitioning and Apache Spark/PySpark.
- Introduce master, golden, reference, and static data management.
- Schedule ETL runs using Apache Airflow.
- Containerize the application with Docker.
- Deploy the pipeline and database on AWS or another cloud platform.
- Add structured logging, retry handling, failure alerts, and CI workflows.

## Learning Outcomes

This project demonstrates practical experience with:

- ETL pipeline design and implementation
- Python-based data transformation
- Relational database modeling
- PostgreSQL integration
- SQL-based business analytics
- FastAPI and React web application development
- Authentication and protected dashboards
- Data validation and testing
- Dashboard development
- Git-based project organization

## Author

**Santhosh Kumar G**

- GitHub: [@Santhuji](https://github.com/Santhuji)

---

*Built as a hands-on project to develop practical data engineering skills through data ingestion, transformation, database loading, validation, analytics, and web ordering.*
