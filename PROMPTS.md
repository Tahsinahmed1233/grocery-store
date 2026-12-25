# Prompt Log

## Step 1 — Setup, Database Models, First Push

- **Date:** 2026-12-25
- **Prompt:**

> Project: Smart Grocery Delivery Platform (university project).
> Stack: Django 5.2 LTS with Django templates, SQLite, Tailwind (added in a later step).
> Machine: Windows, Python 3.12.10, Git 2.56.1 (already configured).
> Work only inside the open folder. I am new to Git and GitHub, so you do all of it.
> Repository: https://github.com/Tahsinahmed1233/grocery-store
>
> Do only step 1: setup, database models, first push.
>
> 1. Check the folder and the remote repository first. If either already has files, stop and tell me.
> 2. Create a virtual environment "venv". Install Django 5.2 and python-dotenv, and pin them in requirements.txt.
> 3. Create a Django project "config" with apps "accounts", "catalog" and "cart".
> 4. Load SECRET_KEY and DEBUG from .env. Generate a new key. Add .env.example with placeholders only.
> 5. Models:
>    - accounts.User extends AbstractUser, with role = customer (default) or admin. Superusers get role admin; role admin gets is_staff. Set AUTH_USER_MODEL before the first migration.
>    - catalog.Category: unique name, unique slug.
>    - catalog.Product: category (PROTECT), name, description, unit, price (Decimal, not negative), stock (not negative), rating (Decimal 0 to 5, default 0), image_url (optional), is_active, created_at.
>    - cart.Cart: one per user.
>    - cart.CartItem: cart, product, quantity (at least 1), unique per cart and product.
> 6. Run migrations. Add a few short model tests and run them with "manage.py check".
> 7. Create .gitignore (venv, .env, db.sqlite3, __pycache__, media), a short README.md with run instructions, and PROMPTS.md containing this prompt word for word, the date, and the result.
> 8. Initialise Git on branch main and add the remote. Before committing, confirm that .env, venv and db.sqlite3 are not staged. Commit and push. Never force push.
>
> Rules: never commit or print passwords, tokens or secret keys. If sign-in is needed, stop and tell me what to click; never ask me to type a password in this chat.
> For every later step that works: update PROMPTS.md, commit and push.
> Finish by telling me in simple words what you did, the test results, and anything I must do.

- **Result:**
  - Confirmed both the local workspace folder and the remote GitHub repository were empty.
  - Created virtual environment `venv` with Python 3.12.10, installed `Django==5.2.20` and `python-dotenv==1.2.4`, and pinned all installed packages in `requirements.txt`.
  - Created Django project `config` and apps `accounts`, `catalog`, and `cart`.
  - Configured `config/settings.py` to load `SECRET_KEY` and `DEBUG` from `.env`, generated a local `.env` with a random secret key (not printed or committed), and added `.env.example` with placeholders.
  - Implemented `accounts.User` (and set `AUTH_USER_MODEL = 'accounts.User'` before the first migration), `catalog.Category`, `catalog.Product`, `cart.Cart`, and `cart.CartItem`, plus admin registrations.
  - Generated and applied initial migrations (`accounts.0001_initial`, `catalog.0001_initial`, `cart.0001_initial`).
  - Added model tests across `accounts`, `catalog`, and `cart`: `manage.py check` reported `0` issues and `manage.py test` passed (`11/11` tests OK).
  - Created `.gitignore`, `README.md`, and `PROMPTS.md`.
  - Initialized Git on branch `main`, added remote `origin`, verified `.env`, `venv`, and `db.sqlite3` were not staged, committed, and pushed to GitHub.
