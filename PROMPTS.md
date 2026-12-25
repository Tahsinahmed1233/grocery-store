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

## Step 2 — Accounts Pages for Customer and Admin Roles

- **Date:** 2026-12-25
- **Prompt:**

> Step 2 only: accounts pages for customer and admin roles.
>
> 1. Add a shared templates/base.html styled with Tailwind (CDN browser script), mobile friendly, with a navbar: store name, and either Sign up / Log in, or the username and a Log out button. Show Django messages.
> 2. Add a simple home page at "/".
> 3. Using Django's built-in auth, add sign up, log in and log out. Log out must use POST with CSRF.
> 4. Public sign up always creates a customer. It must be impossible to get the admin role or staff access through it, even by editing the request.
> 5. Show a "Manage store" link to /admin/ only to users with role admin.
> 6. Add tests for sign up, log in, log out, the role protection and link visibility. Run check and all tests.
> 7. If everything passes, add this prompt and its result to PROMPTS.md, commit and push. Then tell me briefly in simple words what you did and how to start the server.

- **Result:**
  - Configured `TEMPLATES[0]['DIRS']` and auth redirect settings in `config/settings.py`.
  - Added mobile-friendly `templates/base.html` using Tailwind CSS browser script CDN (`@tailwindcss/browser@4`), responsive navbar (store name `FreshMart`, `Sign up`/`Log in` or `username` + POST/CSRF `Log out` button), conditional `Manage store` link (`/admin/`) shown only when `user.role == 'admin'`, and Django messages display.
  - Added `templates/home.html` mapped at `/`.
  - Added `accounts/forms.py` (`SignUpForm` exposing only `username`, `email`, and passwords, and explicitly forcing `role=customer`, `is_staff=False`, `is_superuser=False` on save; plus `LoginForm`).
  - Added `accounts/views.py`, `accounts/urls.py`, `templates/accounts/signup.html`, and `templates/accounts/login.html` using Django's built-in `LoginView` and `LogoutView` (POST-only with CSRF).
  - Added view and security tests in `accounts/tests.py`: `manage.py check` reported `0` issues and `manage.py test` passed (`16/16` tests OK in 9.391s).
  - Committed and pushed to `origin/main`.

## Step 3 — Admin Product Management Using Django Admin

- **Date:** 2026-12-25
- **Prompt:**

> Step 3 only: admin product management using Django admin.
>
> 1. Users with role admin (not only superusers) must be able to view, add, edit and delete Category and Product in /admin/. Customers and logged-out visitors must not. Admins who are not superusers must not manage users.
> 2. Product list: show name, category, price, stock, rating, is_active; search by name; filter by category and is_active; edit price, stock and is_active from the list. Auto-fill category slug from name.
> 3. Deleting a category that has products must show a clear message, not crash.
> 4. Add a command "manage.py seed_products" that creates 5 grocery categories and 25 products with realistic BDT prices, stock, units and varied ratings. Leave image_url empty. Running it twice must not create duplicates or overwrite my edits.
> 5. Run the command once, add tests for permissions and the command, then run check and all tests.
> 6. If everything passes, add this prompt and its result to PROMPTS.md, commit and push. Summarise briefly in simple words.

- **Result:**
  - Added `StoreAdminPermissionMixin` in `catalog/admin.py` so users with `role='admin'` (and superusers) can view, add, edit, and delete `Category` and `Product` in `/admin/`, while customers (even with `is_staff=True`) and logged-out visitors cannot.
  - Restricted `accounts/admin.py` (`UserAdmin`) so only superusers can manage users; non-superuser admins cannot view, add, edit, or delete users.
  - Updated `ProductAdmin` (`list_display=('name', 'category', 'price', 'stock', 'rating', 'is_active')`, `search_fields=('name',)`, `list_filter=('category', 'is_active')`, `list_editable=('price', 'stock', 'is_active')`) and kept `prepopulated_fields={'slug': ('name',)}` on `CategoryAdmin`.
  - Handled protected category deletion in `CategoryAdmin` (`delete_view`, `delete_model`, `delete_queryset`) so attempting to delete a category with products shows a clear error message instead of crashing.
  - Added `catalog/management/commands/seed_products.py` using `get_or_create` to seed 5 grocery categories and 25 products with realistic BDT prices, stock, units, varied ratings (3.8–4.9), and empty `image_url`, without duplicating or overwriting edits on re-run.
  - Ran `manage.py seed_products` (created 5 categories, 25 products).
  - Added permission, protected-delete, admin config, and `seed_products` idempotency tests in `catalog/tests.py`.
  - `manage.py check` reported `0` issues and `manage.py test` passed (`22/22` tests OK in 25.380s).
  - Committed and pushed to `origin/main`.

## Step 4 — Customer Product Catalog

- **Date:** 2026-12-25
- **Prompt:**

> Step 4 only: customer product catalog.
>
> 1. Page "/products/", open to everyone, showing active products as responsive Tailwind cards: name, category, unit, price in BDT (৳), rating, in stock / out of stock, and a placeholder if image_url is empty.
> 2. Search by name or description. Filter by category, minimum price, maximum price and minimum rating. All combine, use GET parameters and keep their values in the form. Add a "Clear filters" link.
> 3. Paginate 12 per page and keep the filters when changing pages. Show the result count and a "No products found" message.
> 4. Ignore invalid filter values (text, negative, NaN, unknown category) instead of crashing.
> 5. Product detail page at "/products/<id>/"; inactive products return 404.
> 6. Link the catalog from the navbar and home page.
> 7. Add tests for each filter, combined filters, invalid values, pagination and inactive products. Run check and all tests.
> 8. If everything passes, add this prompt and its result to PROMPTS.md, commit and push. Summarise briefly in simple words.

- **Result:**
  - Added `catalog/views.py` and `catalog/urls.py` wired at `/products/` in `config/urls.py`.
  - Implemented public `product_list` showing active products only (`is_active=True`) with combined GET filters (`q` searching name/description, `category` by slug, `min_price`, `max_price`, `min_rating`), safe parsing that ignores invalid values (text, negative, NaN/Infinity, out-of-range rating, unknown category), 12-per-page pagination preserving active filters, result count, and form value persistence.
  - Implemented public `product_detail` at `/products/<id>/` returning 404 for inactive products.
  - Created responsive Tailwind templates `templates/catalog/product_list.html` (cards with BDT `৳` price, rating, stock badge, empty-image placeholder, filter form, `Clear filters` link, pagination, and `No products found` state) and `templates/catalog/product_detail.html`.
  - Linked `/products/` from the navbar (`templates/base.html`) and home page (`templates/home.html`).
  - Added 7 view tests in `catalog/tests.py` (`CatalogViewTests`).
  - `manage.py check` reported `0` issues and `manage.py test` passed (`29/29` tests OK in 33.802s).
  - Committed and pushed to `origin/main`.

## Step 5 — Shopping Cart

- **Date:** 2026-12-25
- **Prompt:**

> Step 5 only: shopping cart.
>
> 1. "Add to cart" (with quantity) on the catalog cards and product detail page. Logged-out visitors are sent to log in, then back to the product they were viewing.
> 2. Page "/cart/": each item with name, unit, current price, quantity, subtotal, update and remove buttons, plus the cart total in BDT. Show an empty-cart message with a link to the catalog.
> 3. Adding the same product again increases its quantity. Quantity must be a whole number of at least 1 and never above stock. Out-of-stock or inactive products cannot be added. If stock drops or a product becomes inactive later, show a warning and leave it out of the total.
> 4. All changes use POST with CSRF. Users can only see and change their own cart.
> 5. Show the cart item count in the navbar.
> 6. No checkout or payment yet.
> 7. Add tests for all the rules above. Run check and all tests.
> 8. If everything passes, update README.md with the current features and setup steps (install requirements, create .env, migrate, seed_products, createsuperuser, runserver), add this prompt and its result to PROMPTS.md, commit and push. Summarise briefly in simple words.

- **Result:**
  - Added `cart/views.py`, `cart/urls.py` (wired at `/cart/`), and `cart/context_processors.py` (registered in `config/settings.py`) for navbar cart item count.
  - Added `templates/cart/cart_detail.html` showing each item's name, unit, current price (`৳`), quantity update form, remove button, subtotal, warnings for inactive/out-of-stock/over-stock items (excluded from total), cart total in BDT, and empty-cart state with a link to `/products/`. No checkout or payment added.
  - Added **Add to cart** (with quantity) forms on `templates/catalog/product_list.html` and `templates/catalog/product_detail.html`; logged-out visitors are redirected to `/accounts/login/?next=/products/<id>/` and returned to the product after login.
  - Enforced strict whole-number quantity validation (`>= 1`, `<= stock`), cumulative quantity checks on repeat adds, rejection of out-of-stock/inactive products, POST-only (`@require_POST`) + CSRF protection, and strict per-user cart isolation (`cart__user=request.user`).
  - Updated navbar in `templates/base.html` with a Cart link and live item-count badge.
  - Added 11 cart view/security tests in `cart/tests.py`. (`test_users_cannot_access_or_modify_other_users_cart` initially picked up Alice's unread flash message by reusing the same test `Client`; switching Bob to a separate `Client()` fixed it.)
  - `manage.py check` reported `0` issues and `manage.py test` passed (`40/40` tests OK in 43.063s).
  - Updated `README.md` with current features and full setup steps, updated `PROMPTS.md`, committed, and pushed to `origin/main`.

## Final Check

- **Date:** 2026-12-25
- **Prompt:**

> Final check only. Do not add features.
>
> 1. Clone https://github.com/Tahsinahmed1233/grocery-store into a new temporary folder outside this project.
> 2. In that copy, follow README.md exactly: create a venv, install requirements, create .env from .env.example with a new key, migrate, seed_products, check and test. Skip createsuperuser.
> 3. Check the Git history for any committed .env, database, password or secret key. Do not print secret values.
> 4. Check that PROMPTS.md has the prompts for steps 1 to 5.
> 5. Fix only real problems you find, in this project folder. Then add this prompt and its result to PROMPTS.md, commit and push.
> 6. Tell me in simple words what passed and what you fixed. Tell me the temporary folder's path so I can delete it.

- **Result:**
  - Cloned `https://github.com/Tahsinahmed1233/grocery-store.git` into `C:\Users\Asus\AppData\Local\Temp\grocery-store-check`.
  - Followed `README.md` setup steps (skipping `createsuperuser` and `runserver`): created `venv`, installed pinned `requirements.txt`, created `.env` from `.env.example` with a new random `SECRET_KEY` (not printed), ran `migrate` (all OK), `seed_products` (`5` categories, `25` products), `check` (`0` issues), and `test` (`40/40` passed in 62.768s).
  - Audited all 5 Git commits: `0` hits for `.env`, database files, `venv/`, `__pycache__/`, `django-insecure-`, hardcoded `SECRET_KEY`, private keys, or GitHub tokens. The only `password=` occurrences are dummy test user passwords in `accounts/tests.py`, `cart/tests.py`, and `catalog/tests.py`.
  - Verified `PROMPTS.md` contains exact prompts, dates, and results for Steps 1 through 5.
  - No issues found and no code fixes required. Updated `PROMPTS.md`, committed, and pushed to `origin/main`.
