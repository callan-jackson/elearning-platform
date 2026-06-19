"""
Forms with proper validation and CSRF protection.
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import User, StatusUpdate

class CustomUserCreationForm(UserCreationForm):
    """Registration form with additional fields and validation"""
    
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=User.ROLE_CHOICES[:-1])  # Exclude admin
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 
                 'password1', 'password2')
    
    def clean_email(self):
        """Ensure email uniqueness"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("Email already registered.")
        return email
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        if commit:
            user.save()
        return user


class UserProfileForm(forms.ModelForm):
    """Form for updating user profile"""
    
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'bio', 'avatar', 
                 'date_of_birth', 'phone_number', 'address', 'city', 'country']
        widgets = {
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'bio': forms.Textarea(attrs={'rows': 4}),
            'address': forms.Textarea(attrs={'rows': 2}),
        }


class StatusUpdateForm(forms.ModelForm):
    """Form for creating status updates"""
    
    class Meta:
        model = StatusUpdate
        fields = ['content', 'is_public']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'placeholder': 'What\'s on your mind?'}),
        }


class UserSearchForm(forms.Form):
    """Search form for finding users"""
    
    query = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Search users by name or username...',
            'class': 'form-control'
        })
    )
    role = forms.ChoiceField(
        choices=[('', 'All')] + User.ROLE_CHOICES[:-1],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )