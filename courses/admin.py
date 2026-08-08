"""
Admin configuration for courses app
"""

from django.contrib import admin

from .models import Assignment, Course, CourseFeedback, CourseMaterial, Enrollment


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ['code', 'title', 'teacher', 'credits', 'max_students', 'is_active']
    list_filter = ['is_active', 'credits', 'start_date', 'end_date']
    search_fields = ['code', 'title', 'description', 'teacher__username']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'start_date'


@admin.register(CourseMaterial)
class CourseMaterialAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'material_type', 'uploaded_by', 'uploaded_at']
    list_filter = ['material_type', 'uploaded_at']
    search_fields = ['title', 'description', 'course__code']
    date_hierarchy = 'uploaded_at'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'enrolled_at', 'is_active', 'is_blocked', 'grade']
    list_filter = ['is_active', 'is_blocked', 'enrolled_at', 'grade']
    search_fields = ['student__username', 'course__code']
    date_hierarchy = 'enrolled_at'


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ['title', 'course', 'due_date', 'points']
    list_filter = ['due_date', 'course']
    search_fields = ['title', 'description', 'course__code']
    date_hierarchy = 'due_date'


@admin.register(CourseFeedback)
class CourseFeedbackAdmin(admin.ModelAdmin):
    list_display = ['student', 'course', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['student__username', 'course__code', 'comment']
    date_hierarchy = 'created_at'