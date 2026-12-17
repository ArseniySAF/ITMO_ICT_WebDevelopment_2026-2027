from pathlib import Path
import sys

# Lab 2 runs its own database with the original hotel application's migrations.
sys.path.append(str(Path(__file__).resolve().parents[2] / "laboratory_work_3"))

from config.settings import *  # noqa: E402,F403


ROOT_URLCONF = "webconfig.urls"
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.messages",
    "booking",
    *INSTALLED_APPS,
]
MIDDLEWARE = [
    *MIDDLEWARE,
    "django.contrib.messages.middleware.MessageMiddleware",
]
TEMPLATES[0]["OPTIONS"]["context_processors"] += [
    "django.contrib.auth.context_processors.auth",
    "django.contrib.messages.context_processors.messages",
]
TEMPLATES.append({
    "BACKEND": "django.template.backends.jinja2.Jinja2",
    "APP_DIRS": True,
    "OPTIONS": {
        "environment": "webconfig.jinja.environment",
        "context_processors": TEMPLATES[0]["OPTIONS"]["context_processors"],
    },
})
DATABASES["default"]["NAME"] = os.environ.get("LAB2_DB_NAME", "lab2_hotel")
if DATABASES["default"]["NAME"] in {"hotel", "lab3_practice"}:
    raise ValueError("Для ЛР № 2 укажите отдельную базу данных.")

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "reservations"
LOGOUT_REDIRECT_URL = "catalog"
