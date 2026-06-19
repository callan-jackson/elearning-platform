"""
Django application configuration for the courses app.

This module configures the course management system within the eLearning platform,
handling all academic course-related functionality including course creation,
enrollment management, materials, assignments, and feedback systems.

Core Functionality:
    - Course creation and management by teachers
    - Student enrollment and withdrawal processes
    - Course material upload and organization
    - Assignment creation with deadline tracking
    - Student feedback and rating system
    - Academic progress tracking

Integration Points:
    - User authentication through accounts app
    - Real-time notifications for course events
    - Chat room creation for course communication
    - RESTful API endpoints for mobile/external access
    - File upload handling for course materials

Database Design:
    - Proper normalization with foreign key relationships
    - UUID primary keys for security and scalability
    - Efficient indexing for query performance
    - Cascade deletion rules for data integrity
"""

from django.apps import AppConfig


class CoursesConfig(AppConfig):
    """
    Django application configuration for course management system.
    
    Configures the courses app within the eLearning platform, providing
    comprehensive academic course management with proper database configuration,
    model relationships, and integration with other platform components.
    
    Configuration:
        - default_auto_field: Uses BigAutoField for primary keys to support large datasets
        - name: Application identifier for Django's app registry
        - verbose_name: Human-readable name for admin interface and documentation
    
    Academic Features:
        - Multi-role course access (teachers create, students enroll)
        - Comprehensive enrollment management with capacity limits
        - File-based material distribution system
        - Assignment and deadline tracking
        - Course evaluation and feedback collection
    
    Technical Features:
        - Database optimization with proper indexing
        - File upload handling with organized storage
        - REST API integration for external access
        - Real-time notification integration
        - Performance optimization through select_related queries
    """
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'courses'
    verbose_name = 'Course Management System'