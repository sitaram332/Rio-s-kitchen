# Rio's Kitchen

A responsive restaurant ordering website built with Python Flask and SQLite.

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Create and activate a virtual environment (recommended).
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Start the site:
   ```bash
   python app.py
   ```
6. Open http://127.0.0.1:5000

The SQLite database is created automatically on first run.

## Demo accounts
- **Admin:** `admin@rioskitchen.com` / `RioAdmin@123`
- **Customer:** `customer@example.com` / `Customer@123`

Customers can also create their own account from the Register page.

## Features
- Restaurant landing page and menu with food photography
- Customer registration and login
- Session-based shopping cart and checkout
- Customer order history
- Admin dashboard, order list, status updates and basic revenue/customer totals
- Password hashing and role-based page access

## Before publishing
Change `SECRET_KEY`, change the demo admin password, disable Flask debug mode, use HTTPS, and deploy behind a production WSGI server. This starter project is intended for local demonstration, not production payment processing. Images are loaded from Unsplash URLs and need an internet connection.
