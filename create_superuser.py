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

# Never ship a hard-coded password. Use ADMIN_PASSWORD from the environment;
# if it's not set, generate a strong random one and print it once.
admin_password = os.environ.get('ADMIN_PASSWORD')
if not admin_password:
    from django.utils.crypto import get_random_string
    admin_password = get_random_string(16)
    print(f"ADMIN_PASSWORD not set — generated a random password: {admin_password}")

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