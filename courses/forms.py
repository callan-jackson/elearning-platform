"""
Forms for course management with validation
"""

import os

from django import forms
from django.core.exceptions import ValidationError

from .models import Assignment, Course, CourseFeedback, CourseMaterial

# Extensions teachers are allowed to share as course material
ALLOWED_MATERIAL_EXTENSIONS = {
    'pdf', 'doc', 'docx', 'ppt', 'pptx', 'xls', 'xlsx',
    'txt', 'md', 'csv', 'zip',
    'png', 'jpg', 'jpeg', 'gif',
    'mp4', 'webm', 'mp3',
}

# Types the browser would render as active content
BLOCKED_MATERIAL_CONTENT_TYPES = {
    'text/html',
    'application/xhtml+xml',
    'image/svg+xml',
    'application/javascript',
    'text/javascript',
}


class CourseForm(forms.ModelForm):
    """Form for creating/updating courses"""
    
    class Meta:
        model = Course
        fields = ['title', 'code', 'description', 'credits', 
                 'max_students', 'start_date', 'end_date']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
        }
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        
        if start_date and end_date and start_date >= end_date:
            raise ValidationError("End date must be after start date.")
        
        return cleaned_data


class CourseMaterialForm(forms.ModelForm):
    """Form for uploading course materials"""
    
    class Meta:
        model = CourseMaterial
        fields = ['title', 'description', 'material_type', 'file']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }
    
    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            # Limit file size to 10MB
            if file.size > 10 * 1024 * 1024:
                raise ValidationError("File size cannot exceed 10MB.")

            extension = os.path.splitext(file.name)[1].lstrip('.').lower()
            if extension not in ALLOWED_MATERIAL_EXTENSIONS:
                allowed = ', '.join(sorted(ALLOWED_MATERIAL_EXTENSIONS))
                raise ValidationError(f"Files of type '{extension}' are not allowed. Allowed types: {allowed}.")

            content_type = getattr(file, 'content_type', '') or ''
            if content_type.split(';')[0].strip().lower() in BLOCKED_MATERIAL_CONTENT_TYPES:
                raise ValidationError("This file type cannot be uploaded as course material.")
        return file


class CourseFeedbackForm(forms.ModelForm):
    """Form for student feedback"""
    
    class Meta:
        model = CourseFeedback
        fields = ['rating', 'comment']
        widgets = {
            'rating': forms.RadioSelect(choices=[(i, i) for i in range(1, 6)]),
            'comment': forms.Textarea(attrs={'rows': 4}),
        }


class AssignmentForm(forms.ModelForm):
    """Form for creating assignments"""
    
    class Meta:
        model = Assignment
        fields = ['title', 'description', 'due_date', 'points']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }