# Default to development settings so `manage.py` commands work without an
# explicit --settings flag. Production deploys point DJANGO_SETTINGS_MODULE at
# elearning_platform.settings.production instead (see wsgi.py / application.py).
from .base import *  # noqa: F401,F403
