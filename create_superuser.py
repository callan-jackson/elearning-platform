"""
Script to create superuser during AWS deployment.
This runs automatically when the app is deployed to create an admin account.
"""

import os

import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'elearning_platform.settings.production')
django.setup()

from accounts.models import User

# Create admin user if it doesn't exist
admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
admin_email = os.environ.get('ADMIN_EMAIL', 'admin@example.com')

# Never ship a hard-coded password and never echo one to the deployment log.
admin_password = os.environ.get('ADMIN_PASSWORD')
if not admin_password:
    raise SystemExit("ADMIN_PASSWORD environment variable must be set to create the admin user.")

if not User.objects.filter(username=admin_username).exists():
    User.objects.create_superuser(
        username=admin_username,
        email=admin_email,
        password=admin_password,
        role='admin'
    )
    print(f"Created admin user: {admin_username}")
else:
    print(f"Admin user {admin_username} already exists")