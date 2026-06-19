"""
Django application configuration for the accounts app.

This module configures the accounts application within the eLearning platform,
handling user authentication, profile management, and role-based access control.
The accounts app serves as the foundation for all user-related functionality.

Responsibilities:
    - User registration and authentication
    - Role-based permissions (Student, Teacher, Admin)
    - User profile management with avatars and bio
    - Social features (following, status updates)
    - Dashboard functionality with personalized content

Integration:
    - Extends Django's AbstractUser for custom user model
    - Integrates with courses app for enrollment management
    - Provides authentication for chat and API apps
    - Supports REST API with proper serialization
"""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """
    Django application configuration for user account management.
    
    Configures the accounts app within the eLearning platform, setting up
    proper database field configuration and app metadata for Django's
    application registry system.
    
    Configuration:
        - default_auto_field: Uses BigAutoField for primary keys
        - name: Application name for Django's app registry
        - verbose_name: Human-readable app name for admin interface
    
    Features:
        - Custom user model extending AbstractUser
        - Role-based authentication system
        - Profile management with file uploads
        - Social networking capabilities
        - RESTful API endpoints
    """
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    verbose_name = 'User Account Management'