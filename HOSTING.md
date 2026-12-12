# Free test hosting (PythonAnywhere)

This guide deploys VIBE STYLE to a free **PythonAnywhere** account for a short test. It uses this project's existing Django, SQLite, and local media setup, so you do not need to add a separate database or a Node.js build step.

> **Free-plan limits:** PythonAnywhere currently lists 100 CPU seconds, 512 MiB of disk space, one web app/worker, and a one-month expiry for free accounts. This is suitable for trying out the site, not for a long-running store. Check the [current free-account limits](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) before starting; plans can change.

## Before you start

- Have the project available in a Git repository that PythonAnywhere can access, or be ready to upload the project files. For a private GitHub repository, use SSH access rather than putting a password or access token in a command.
- Use a **test-only** copy of the site and fake customer/order details. Do not upload real customer information.
- Do not publish a Django secret key, passwords, or other credentials in GitHub. This project's current `settings.py` contains a development secret key and has `DEBUG` enabled; follow the settings step below before making the site public. Treat the existing key as compromised and do not reuse it.

## 1. Create your PythonAnywhere account and upload the code

1. Sign up at [pythonanywhere.com](https://www.pythonanywhere.com/).
2. Open the **Consoles** tab and start a **Bash** console.
3. Clone the repository into your home directory (replace the example URL with your repository's URL):

   ```bash
   git clone https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git ~/website
   cd ~/website
   ```

   For a private GitHub repository, first add a PythonAnywhere SSH public key to your GitHub account, then use its SSH URL instead:

   ```bash
   git clone git@github.com:YOUR-USERNAME/YOUR-REPOSITORY.git ~/website
   ```

   If you upload a ZIP instead, extract it so `~/website/manage.py` exists. Do not upload your local `.venv` directory.

## 2. Create a virtual environment and install the app's packages

Choose a Python version of **3.10 or newer** that is available in the Web tab, and use that same version for the virtual environment and web app. For example, if Python 3.10 is available:

```bash
mkvirtualenv --python=/usr/bin/python3.10 website-venv
workon website-venv
cd ~/website
pip install Django==5.2.12 Pillow
```

If you select another Python version in the Web tab, change the `python3.10` part to match it.

## 3. Make Django settings safe for the hosted site

Open `menswear_project/settings.py` in PythonAnywhere's file editor. Replace the existing `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS` assignments with:

```python
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = os.environ.get('DJANGO_DEBUG', 'False').lower() == 'true'
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ['DJANGO_ALLOWED_HOSTS'].split(',')
    if host.strip()
]
```

The existing settings already import `os`. Also add this setting just after `STATIC_URL`:

```python
STATIC_ROOT = BASE_DIR / 'staticfiles'
```

Do not set `DEBUG=True` or use `ALLOWED_HOSTS = ['*']` on the hosted site.

## 4. Create and configure the PythonAnywhere web app

1. Open the **Web** tab and choose **Add a new web app**.
2. Select your free `pythonanywhere.com` address.
3. Choose **Manual configuration** (not the automatic Django project option) and select the same Python version used for `website-venv`.
4. In the web app's **Virtualenv** section, enter:

   ```text
   /home/YOUR-USERNAME/.virtualenvs/website-venv
   ```

   Replace `YOUR-USERNAME` with your PythonAnywhere username.
5. In the **Code** section, open the WSGI configuration file linked there. Replace its contents with the following, filling in your username and your actual hostname:

   ```python
   import os
   import sys

   project_home = '/home/YOUR-USERNAME/website'
   if project_home not in sys.path:
       sys.path.insert(0, project_home)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'menswear_project.settings'
   os.environ['DJANGO_SECRET_KEY'] = 'PASTE-A-NEW-SECRET-HERE'
   os.environ['DJANGO_DEBUG'] = 'False'
   os.environ['DJANGO_ALLOWED_HOSTS'] = 'YOUR-USERNAME.pythonanywhere.com'

   # Optional: set this to your WhatsApp business number with country code.
   os.environ['WHATSAPP_BUSINESS_NUMBER'] = ''

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```

   Generate a new secret in the Bash console (with the virtual environment active):

   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

   Paste the generated value into the WSGI file. Keep this value private and do not commit the WSGI file or secret to your repository. The WSGI file linked from the PythonAnywhere Web tab is separate from the project's `menswear_project/wsgi.py`.

## 5. Prepare the database and static files

In the Bash console:

```bash
workon website-venv
cd ~/website
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
```

Use the prompts to create your test admin account. If the repository already contains a `db.sqlite3` file with data, `migrate` will update that database rather than start with a blank one. Make a backup before replacing or changing a database you need.

## 6. Map static and uploaded media files

In the PythonAnywhere **Web** tab, add these entries under **Static files**. Replace `YOUR-USERNAME` with your account name:

| URL | Directory |
| --- | --- |
| `/static/` | `/home/YOUR-USERNAME/website/staticfiles` |
| `/media/` | `/home/YOUR-USERNAME/website/media` |

The first directory is created/populated by `collectstatic`; the second is where uploaded product and category images are stored. PythonAnywhere's static-file mapping instructions are in its [Django static files guide](https://help.pythonanywhere.com/pages/DjangoStaticFiles/).

## 7. Reload and test the site

1. Click **Reload** in the PythonAnywhere Web tab.
2. Open `https://YOUR-USERNAME.pythonanywhere.com/`.
3. Sign in to `https://YOUR-USERNAME.pythonanywhere.com/admin-dashboard/` using the superuser created above. Django admin is at `/admin/`.
4. Add a test product and image, create a customer account, and try the cart and checkout. Checkout is cash on delivery; no card payment is processed.
5. If the site shows an error, open the **Log files** section on the Web tab and inspect the error log. After code or WSGI changes, reload the web app.

## Updating the test deployment

After pushing changes to the repository, run these commands in the PythonAnywhere Bash console:

```bash
cd ~/website
git pull
workon website-venv
pip install Django==5.2.12 Pillow
python manage.py migrate
python manage.py collectstatic --noinput
```

Then click **Reload** in the Web tab. If you add dependencies to the project, install them in `website-venv` too.

## Important limitations and next steps

- The free account is temporary and resource-limited. Keep the 512 MiB disk limit in mind when uploading product images, and back up your test database and media if you need to keep them.
- Password reset currently uses Django's console email backend, so it prints reset messages in logs instead of emailing customers.
- The site uses external CDNs for Tailwind CSS, Font Awesome, and Google Fonts; those visual assets need an internet connection in the visitor's browser.
- Do not use the test site for real orders or customer data. Before upgrading or using a production host, replace the test secrets, configure production-grade database and media storage, set up real email, and review Django's [deployment checklist](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/).
- Render's free web services are another option for a disposable demo, but its free service filesystem is ephemeral: local SQLite data and uploaded media can be lost when a service restarts, redeploys, or spins down. Its free Postgres databases also currently expire after 30 days. See [Render's free-plan details](https://render.com/docs/free) before choosing it.

## Official references

- [PythonAnywhere: Deploy an existing Django project](https://help.pythonanywhere.com/pages/DeployExistingDjangoProject/)
- [PythonAnywhere: Free account features](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/)
- [PythonAnywhere: Disk quota](https://help.pythonanywhere.com/pages/DiskQuota/)
- [PythonAnywhere: Django static files](https://help.pythonanywhere.com/pages/DjangoStaticFiles/)
- [Render: Deploy for free and service limitations](https://render.com/docs/free)
