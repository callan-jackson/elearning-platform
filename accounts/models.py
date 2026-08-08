"""
User models for my eLearning platform - CS Student Implementation

I extended Django's built-in User model to add the features I needed for this coursework.
This follows the patterns we learned in the web development lectures about proper
authentication and user management.

Key things I implemented:
- Role-based user system (students vs teachers)
- User profiles with additional info like bio and avatar
- Social features like following other users
- Status updates system

I used UUID primary keys because they're more secure than auto-incrementing integers
and work better in distributed systems (something I learned about in databases).
"""

import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    """
    My custom User model that extends Django's built-in AbstractUser.
    
    I needed to extend the default user model because the assignment requires
    different types of users (students and teachers) with different permissions.
    This is a common pattern in Django when you need extra user fields.
    
    The three user roles I implemented:
        - Student: Can enroll in courses, chat, post status updates
        - Teacher: Can create courses, upload materials, see enrollment lists
        - Admin: Full access to everything (for managing the platform)
    
    I added extra fields like bio, avatar, address etc. because the assignment
    said to "collect and store an appropriate amount of information about each user".
    """
    
    # The three user types the assignment asked for
    ROLE_CHOICES = [
        ('student', 'Student'),     # Most users will be students
        ('teacher', 'Teacher'),     # Teachers can create courses and manage content
        ('admin', 'Administrator'), # Admins can manage everything
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    email = models.EmailField(_('email address'), unique=True)
    bio = models.TextField(max_length=500, blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    phone_number = models.CharField(max_length=20, blank=True)
    
    address = models.TextField(blank=True)  # Assignment wanted extra profile info
    city = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)  # Track logins
    login_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']  # Show newest users first
        indexes = [
            models.Index(fields=['role']),  # Query by role a lot
            models.Index(fields=['email']), # Email lookups
        ]
    
    def __str__(self):
        return f"{self.get_full_name()} ({self.role})"
    
    def get_absolute_url(self):
        return reverse('accounts:dashboard', kwargs={'pk': self.pk})
    
    @property
    def is_teacher(self):
        """Shortcut to check if user is a teacher - makes templates cleaner"""
        return self.role == 'teacher'
    
    @property
    def is_student(self):
        """Shortcut to check if user is a student - used everywhere in my code"""
        return self.role == 'student'
    
    @property
    def display_name(self):
        return self.get_full_name() or self.username


class StatusUpdate(models.Model):
    """Status updates for user home pages"""
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='status_updates')
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Privacy settings
    is_public = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.content[:50]}..."


class UserConnection(models.Model):
    """Tracks connections/follows between users"""
    
    follower = models.ForeignKey(User, on_delete=models.CASCADE, related_name='following')
    following = models.ForeignKey(User, on_delete=models.CASCADE, related_name='followers')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['follower', 'following']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.follower} follows {self.following}"