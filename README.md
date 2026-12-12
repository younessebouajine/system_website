# VIBE STYLE — Menswear Store

VIBE STYLE is a Django-powered online menswear storefront. Customers can browse and filter products, manage a shopping bag, place cash-on-delivery orders, and manage their accounts. Staff can manage the catalog and orders through a custom admin dashboard.

## Features

- Responsive home page, product catalog, product details, and category collections.
- Search, filtering by category/size/color/price/availability, and product sorting.
- Shopping bag with stock and size/color variant checks.
- Customer registration, sign-in, profile editing, password change/reset, and order history.
- Wishlist and product reviews (reviews are available to customers with a delivered order and require staff approval).
- Checkout with **cash on delivery**. Order confirmation includes a WhatsApp link for contacting the store.
- Newsletter signup.
- Staff dashboard for products, categories, orders, and customers; Django admin also provides review approval and newsletter subscriber management.

## Technology

- **Python 3.10+** and **Django 5.2.12** for the application, routing, authentication, forms, and database access.
- **SQLite** for the local database (`db.sqlite3`).
- **Django templates**, HTML, and **Tailwind CSS** (loaded from its CDN) for the pages and styling.
- Small amounts of **vanilla JavaScript** for responsive navigation.
- **Pillow** for product and category image uploads.
- **Font Awesome** and **Google Fonts** are loaded from external CDNs.

There is no Node.js build step. An internet connection is needed while viewing the site for the externally loaded fonts, icons, and Tailwind CSS.

For a step-by-step guide to a free test deployment, see [HOSTING.md](HOSTING.md).

## Run locally

### 1. Install Python

Install Python 3.10 or newer and `pip`. Check that they are available:

```bash
python --version
python -m pip --version
```

On some systems, the Python command is `python3` instead of `python`; substitute it in the commands below if needed.

### 2. Open the project and create a virtual environment

From the project directory (the directory containing `manage.py`):

```bash
python -m venv .venv
```

Activate it:

**Linux / macOS**

```bash
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

The project does not currently include a dependency lock or requirements file. Install Django and Pillow into the activated virtual environment:

```bash
python -m pip install Django==5.2.12 Pillow
```

### 4. Set up the database

```bash
python manage.py migrate
```

This creates or updates the local SQLite database. The migrations also add starter product categories. The catalog may still need products to be added from the admin dashboard.

### 5. Create an administrator account

```bash
python manage.py createsuperuser
```

Follow the prompts to set a username and password. This account can sign in to the staff dashboard and Django admin.

### 6. Start the development server

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) for the storefront.

- Custom staff dashboard: [http://127.0.0.1:8000/admin-dashboard/](http://127.0.0.1:8000/admin-dashboard/)
- Django admin: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

Stop the server with `Ctrl+C`. Keep the virtual environment activated whenever you run project commands.

### Optional: configure the WhatsApp contact number

The order confirmation page can direct customers to a WhatsApp number. Set `WHATSAPP_BUSINESS_NUMBER` before starting the server; use the country code and digits (non-digit characters are ignored).

**Linux / macOS**

```bash
export WHATSAPP_BUSINESS_NUMBER="212600123456"
python manage.py runserver
```

**Windows PowerShell**

```powershell
$env:WHATSAPP_BUSINESS_NUMBER = "212600123456"
python manage.py runserver
```

If this setting is not provided, the WhatsApp link opens WhatsApp's contact picker.

## Using the storefront

1. Browse featured items on the home page or choose **Shop** to view the catalog.
2. Search or filter by category, size, color, price, and stock status. Open a product to see its details and available options.
3. Add items to the bag and review quantities and selections on the cart page.
4. Register or sign in, then continue to checkout. Checkout requires an account.
5. Enter delivery details and place the order. The current payment option is cash on delivery; the site does not process card or online payments.
6. Use your account to edit your profile, view order history, and manage your wishlist. A review can be submitted after an order containing that product is marked delivered; it will appear once approved by staff.
7. Subscribe to the newsletter using the form in the page footer.

## Using the admin pages

Only authenticated staff users can open the custom dashboard. Sign in with an account marked as staff (the superuser created above has this access).

1. Open `/admin-dashboard/` and sign in if prompted.
2. Use **Products** to create and update products, including prices, stock, sale prices, visibility, and featured status. From a product's edit page, manage its sizes, colors, and additional images.
3. Use **Categories** to create, edit, activate/deactivate, or delete catalog categories.
4. Use **Orders** to review customer/order details and update fulfillment status (pending, confirmed, processing, shipped, delivered, or cancelled). Cancelling an order restores its stock. A delivered or cancelled order cannot be reopened through this screen.
5. Use **Customers** to view registered shopper accounts.
6. Open **Django admin** at `/admin/` for the standard Django management interface. It includes product review approval and newsletter subscribers, as well as management for store records.

If an account should access the custom dashboard but is not a superuser, a superuser can grant it staff access in Django admin under **Users**.

## Run tests

With the virtual environment activated:

```bash
python manage.py test
```

## Important production notes

The included settings are intended for local development, not direct production deployment. Before deploying, configure a private secret key, set `DEBUG=False`, restrict `ALLOWED_HOSTS`, configure production static/media file serving and a production database, and use a real email backend. Password-reset emails currently use Django's console email backend, so reset messages are printed in the server terminal rather than sent. The development server is not intended for public production traffic.
