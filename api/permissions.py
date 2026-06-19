"""
Custom permissions for REST API implementing role-based access control.

This module implements Django REST Framework custom permissions that enforce
the eLearning platform's security model with role-based access control (RBAC)
and ownership-based permissions. All permissions follow the principle of least
privilege and implement proper authentication checks.

Permission Classes:
    IsOwnerOrReadOnly: Allows read access to all, write access to object owners only
    IsTeacherOrReadOnly: Allows read access to authenticated users, write to teachers

Security Features:
    - Authentication requirement for all write operations
    - Role-based write permissions (teacher role validation)
    - Object-level ownership validation
    - Safe method (GET, HEAD, OPTIONS) accessibility for reads
    - Proper fallback to denial for unauthorized access

Usage:
    These permissions are applied to ViewSets in views.py to enforce
    business rules such as "only teachers can create courses" and
    "only status owners can edit their status updates".
"""

from rest_framework import permissions


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Object-level permission ensuring only owners can modify their content.
    
    Implements ownership-based access control for user-generated content
    such as status updates, profile information, and personal data.
    Provides read access to all users while restricting write operations
    to the content owner only.
    
    Permission Logic:
        - SAFE_METHODS (GET, HEAD, OPTIONS): Allow all users
        - Unsafe methods (POST, PUT, PATCH, DELETE): Require ownership
        - Ownership determined by comparing obj.user with request.user
    
    Use Cases:
        - Status updates (users can only edit their own status)
        - Profile modifications (users can only edit their own profile)
        - User-generated content with privacy controls
    
    Security Benefits:
        - Prevents unauthorized content modification
        - Maintains data integrity through ownership validation
        - Allows public read access for social features
    """
    
    def has_object_permission(self, request, view, obj):
        """
        Determine if the user has permission to access the specific object.
        
        Args:
            request: The HTTP request object containing user information
            view: The view that is handling the request
            obj: The model instance being accessed
        
        Returns:
            bool: True if access is granted, False otherwise
        
        Permission Rules:
            1. All users can read (GET, HEAD, OPTIONS) any object
            2. Only the object owner can modify (POST, PUT, PATCH, DELETE)
            3. Ownership is determined by obj.user == request.user comparison
        """
        # Read permissions granted to all users for public content access
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions restricted to content owner only
        # Ensures data integrity and prevents unauthorized modifications
        return obj.user == request.user


class IsTeacherOrReadOnly(permissions.BasePermission):
    """
    Role-based permission restricting write operations to teacher users.
    
    Implements the eLearning platform's academic hierarchy by allowing
    only users with 'teacher' role to create and modify educational content
    such as courses, assignments, and materials. Provides read access to
    all authenticated users for educational content consumption.
    
    Permission Levels:
        1. View-level: Controls access to ViewSet actions (list, create)
        2. Object-level: Controls access to specific objects (update, delete)
    
    Role Validation:
        - Uses User.is_teacher property for role checking
        - Requires authentication for all operations
        - Enforces teacher role for content creation and modification
    
    Academic Use Cases:
        - Course creation (only teachers can create courses)
        - Course modification (only course teacher can modify)
        - Material upload (only teachers can add course materials)
        - Assignment creation (only teachers can create assignments)
    
    Security Model:
        - Authenticated read access supports student enrollment and browsing
        - Teacher-only write access maintains academic content integrity
        - Object ownership validation prevents cross-teacher modifications
    """
    
    def has_permission(self, request, view):
        """
        Determine if the user has permission to access the view.
        
        View-level permission checking that runs before object-level checks.
        Controls access to ViewSet actions like list, create, and bulk operations.
        
        Args:
            request: The HTTP request object containing user and method information
            view: The ViewSet handling the request
        
        Returns:
            bool: True if view access is granted, False otherwise
        
        Permission Rules:
            1. Read operations: Require authentication (students can browse courses)
            2. Write operations: Require authentication AND teacher role
            3. Unauthenticated users: Denied all access
        
        Business Logic:
            - Students can view all courses for enrollment decisions
            - Teachers can view and create courses for teaching
            - Anonymous users are restricted to maintain platform security
        """
        # Read operations require authentication for educational content access
        # This ensures students can browse courses while maintaining security
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        
        # Write operations require both authentication and teacher role
        # Implements academic hierarchy: only teachers create educational content
        return request.user.is_authenticated and request.user.is_teacher
    
    def has_object_permission(self, request, view, obj):
        """
        Determine if the user has permission to access the specific object.
        
        Object-level permission checking for individual course access.
        Ensures that only the assigned teacher can modify their specific courses,
        preventing cross-teacher content modification and maintaining academic integrity.
        
        Args:
            request: The HTTP request object containing user information
            view: The ViewSet handling the request
            obj: The Course model instance being accessed
        
        Returns:
            bool: True if object access is granted, False otherwise
        
        Permission Rules:
            1. Read access: Granted to all users (students need to view course details)
            2. Write access: Restricted to the assigned course teacher only
            3. Teacher validation: Uses obj.teacher == request.user comparison
        
        Security Benefits:
            - Prevents teachers from modifying other teachers' courses
            - Maintains course content integrity and ownership
            - Supports student access for enrollment and course information
        """
        # Read permissions granted for educational content accessibility
        # Students need to view course details for enrollment decisions
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions restricted to the assigned course teacher
        # Prevents unauthorized modifications and maintains academic ownership
        return obj.teacher == request.user