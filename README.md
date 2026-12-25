# Smart Grocery Delivery Platform

A university project built with Django 5.2 LTS, Django templates, SQLite, and Tailwind CSS (to be added in a later step).

## Project Structure

- `config/` — Django project settings and configuration
- `accounts/` — Custom `User` model with `customer` and `admin` roles
- `catalog/` — `Category` and `Product` models
- `cart/` — `Cart` and `CartItem` models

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

5. Run checks and tests:
   ```powershell
   python manage.py check
   python manage.py test
   ```

6. Start the development server:
   ```powershell
   python manage.py runserver
   ```
