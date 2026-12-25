# FreshMart — Smart Grocery Delivery Platform

A university project built with **Django 5.2 LTS**, **Django templates**, **SQLite**, and **Tailwind CSS** (Play CDN browser script).

## Current Features

- **Accounts & roles (`accounts`):**
  - Custom `User` model with `customer` (default) and `admin` roles.
  - Public **Sign up**, **Log in**, and POST+CSRF **Log out** pages using Django's built-in auth.
  - Public sign up always creates a `customer` account (`is_staff=False`, `is_superuser=False`).
  - **Manage store** link to `/admin/` shown only to users with role `admin`.
- **Admin store management (`/admin/`):**
  - Users with role `admin` (not only superusers) can view, add, edit, and delete **Category** and **Product**.
  - Only **superusers** can manage user accounts.
  - Product list supports search by name, filtering by category and `is_active`, and inline editing of `price`, `stock`, and `is_active`.
  - Safe category deletion displays a clear error message if products are still attached.
  - Idempotent `manage.py seed_products` command creates 5 grocery categories and 25 products with BDT pricing.
- **Customer product catalog (`/products/` & `/products/<id>/`):**
  - Responsive Tailwind product cards showing name, category, unit, price in BDT (`৳`), rating, stock status, and an empty-image placeholder.
  - Combined GET search (`q`) and filters (`category`, `min_price`, `max_price`, `min_rating`) that preserve form values and ignore invalid input.
  - 12-per-page pagination preserving active filters, plus a **Clear filters** link and **No products found** state.
  - Inactive products return `404` on the detail page.
- **Shopping cart (`/cart/`):**
  - **Add to cart** (with quantity) on catalog cards and product detail pages; logged-out visitors are redirected to log in and then back to the product.
  - Item list with name, unit, current price (`৳`), quantity update, remove button, subtotal, and cart total in BDT.
  - Live cart item count badge in the navbar.
  - Enforces whole-number quantities (at least 1, never above stock), prevents adding out-of-stock or inactive products, and warns while excluding items from the total if stock drops or a product becomes inactive later.
  - All cart changes use POST with CSRF and are strictly scoped to the logged-in user.

*(Checkout and payment are not implemented yet.)*

## Project Structure

- `config/` — Django project settings, URLs, WSGI/ASGI
- `accounts/` — Custom `User` model, auth forms/views/URLs, superuser-only user admin
- `catalog/` — `Category` and `Product` models, admin config, `seed_products` command, catalog views/URLs
- `cart/` — `Cart` and `CartItem` models, cart views/URLs, navbar item-count context processor
- `templates/` — Shared Tailwind `base.html`, home page, and app templates

## Setup & Run Instructions (Windows PowerShell)

1. Create and activate the virtual environment:
   ```powershell
   py -3.12 -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

2. Install pinned dependencies:
   ```powershell
   pip install -r requirements.txt
   ```

3. Create your local environment file from the example:
   ```powershell
   Copy-Item .env.example .env
   ```
   Open `.env` and replace `SECRET_KEY` with a strong random secret key.

4. Apply database migrations:
   ```powershell
   python manage.py migrate
   ```

5. Seed sample grocery categories and products (safe to re-run):
   ```powershell
   python manage.py seed_products
   ```

6. Create an admin/superuser account:
   ```powershell
   python manage.py createsuperuser
   ```

7. Run checks and tests (optional):
   ```powershell
   python manage.py check
   python manage.py test
   ```

8. Start the development server:
   ```powershell
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/` in your browser.
