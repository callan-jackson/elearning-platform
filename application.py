"""
WSGI application entry point for AWS Elastic Beanstalk deployment.

This file is what Elastic Beanstalk uses to start my Django application.
It's basically the same as the regular wsgi.py file but configured for production.
"""

import os

from django.core.wsgi import get_wsgi_application

# Use production settings when deployed to AWS
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'elearning_platform.settings.production')

application = get_wsgi_application()