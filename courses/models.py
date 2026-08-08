"""
Models for course management - handles courses, enrollments, and materials.
Basic stuff like creating courses, students enrolling, uploading files etc.
"""

import uuid

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone

from accounts.models import User


class Course(models.Model):
    """
    Course model - represents a single course that teachers create.
    Students can enroll in courses up to the max_students limit.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    teacher = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='taught_courses',
        limit_choices_to={'role': 'teacher'}
    )
    
    code = models.CharField(max_length=20, unique=True)  # Course code like CS101
    credits = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(10)])
    max_students = models.IntegerField(default=30)  # Enrollment limit
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['teacher']),
            models.Index(fields=['code']),
        ]
    
    def __str__(self):
        return f"{self.code}: {self.title}"
    
    def get_absolute_url(self):
        return reverse('courses:detail', kwargs={'slug': self.slug})
    
    @property
    def enrolled_count(self):
        """Count how many students are enrolled"""
        return self.enrollments.filter(is_active=True).count()
    
    @property
    def is_full(self):
        """Check if course is at capacity"""
        return self.enrolled_count >= self.max_students


class CourseMaterial(models.Model):
    """
    For uploading course files like PDFs, videos etc.
    Teachers can upload different types of materials for their courses.
    """
    
    MATERIAL_TYPES = [
        ('lecture', 'Lecture Notes'),
        ('assignment', 'Assignment'),
        ('resource', 'Resource'),
        ('video', 'Video'),
    ]
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='materials')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    material_type = models.CharField(max_length=20, choices=MATERIAL_TYPES)
    file = models.FileField(upload_to='course_materials/%Y/%m/')
    
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)  # Track who uploaded
    uploaded_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"{self.course.code} - {self.title}"


class Enrollment(models.Model):
    """
    Links students to courses. Tracks who's enrolled in what course.
    Teachers can block students and track grades/attendance.
    """
    
    student = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='enrollments',
        limit_choices_to={'role': 'student'}
    )
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    is_blocked = models.BooleanField(default=False)
    
    grade = models.CharField(max_length=2, blank=True)  # A, B, C etc.
    attendance_percentage = models.FloatField(default=0)  # 0-100%
    
    class Meta:
        unique_together = ['student', 'course']
        ordering = ['-enrolled_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.course.code}"


class Assignment(models.Model):
    """
    Assignments for courses - homework, projects etc with due dates and points.
    """
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='assignments')
    title = models.CharField(max_length=200)
    description = models.TextField()
    due_date = models.DateTimeField()
    points = models.IntegerField(default=100)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['due_date']
    
    def __str__(self):
        return f"{self.course.code} - {self.title}"
    
    @property
    def is_overdue(self):
        """Check if assignment is past due date"""
        return timezone.now() > self.due_date


class CourseFeedback(models.Model):
    """
    Student reviews and ratings for courses (1-5 stars with comments).
    """
    
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='feedback')
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['course', 'student']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.username} - {self.course.code} ({self.rating}/5)"