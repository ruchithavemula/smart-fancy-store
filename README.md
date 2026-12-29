# Smart Fancy Store Management and Customer Catalogue System
A B.Tech consultancy project for Sri Vijaya Sai Agencies (fancy store).

**Objectives:** show products online, collect enquiries, control stock and record sales.

**Stack:** Python, Flask, Flask-SQLAlchemy, Flask-WTF, SQLite (PostgreSQL ready), Jinja2, Bootstrap 5, Chart.js, Pytest. Bootstrap, fonts and charts load from the internet.

**Modules:** catalogue, enquiry, admin login, dashboard, products, categories, inventory, enquiries, billing, reports and CSV export.

## Database
- Admin: login, hashed password
- Category 1-many Product
- Product 1-many Enquiry, SaleItem, StockHistory
- Sale 1-many SaleItem (name and price are copied, so old bills never change)

## Folders
`app.py` (start and commands), `models.py`, `shop.py` (customer routes), `admin.py`, `helpers.py` (validation), `templates/`, `static/`, `tests/`

## Setup on Windows
Install Python 3.10 or newer (tick "Add to PATH"). Open this folder in VS Code, then open a terminal.

PowerShell:

    py -m venv venv
    venv\Scripts\Activate.ps1
    pip install -r requirements.txt
    copy .env.example .env

CMD: the same, but activate with `venv\Scripts\activate.bat`.

Edit `.env`: set SECRET_KEY, ADMIN_USERNAME and ADMIN_PASSWORD (8+ characters). Then:

    flask --app app init-db
    flask --app app create-admin
    flask --app app seed
    flask --app app run

Open http://127.0.0.1:5000. Admin login: http://127.0.0.1:5000/admin/login

Run tests with `pytest`.

Demo products are marked "(Demo)". Replace them with real store data.

## Common errors
- *Running scripts is disabled:* `Set-ExecutionPolicy -Scope Process RemoteSigned`
- *Set SECRET_KEY:* the `.env` file is missing or empty.
- *No such table:* run `init-db`.
- *psycopg2 fails to install:* delete that line from requirements.txt if you only use SQLite.

## Deployment
On a host such as Render: build with `pip install -r requirements.txt`, set SECRET_KEY, DATABASE_URL (`postgresql://...`), ADMIN_USERNAME and ADMIN_PASSWORD, run `init-db` and `create-admin`, and start with the Procfile command. Use persistent disk or cloud storage for uploaded images, and HTTPS.
