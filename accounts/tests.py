"""
Unit tests for accounts app
Implements testing patterns from lectures
"""

from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from .models import StatusUpdate, UserConnection

User = get_user_model()


class UserModelTest(TestCase):
    """Test User model"""
    
    def setUp(self):
        self.teacher = User.objects.create_user(
            username='teacher1',
            email='teacher@test.com',
            password='testpass123',
            role='teacher'
        )
        self.student = User.objects.create_user(
            username='student1',
            email='student@test.com',
            password='testpass123',
            role='student'
        )
    
    def test_user_creation(self):
        """Test user is created correctly"""
        self.assertTrue(self.teacher.is_teacher)
        self.assertFalse(self.teacher.is_student)
        self.assertTrue(self.student.is_student)
        self.assertFalse(self.student.is_teacher)
    
    def test_user_str(self):
        """Test user string representation"""
        self.teacher.first_name = 'John'
        self.teacher.last_name = 'Doe'
        self.teacher.save()
        self.assertEqual(str(self.teacher), 'John Doe (teacher)')


class AuthenticationTest(TestCase):
    """Test authentication views"""
    
    def setUp(self):
        self.client = Client()
    
    def test_signup_view(self):
        """Test user registration"""
        response = self.client.post(reverse('accounts:signup'), {
            'username': 'newuser',
            'email': 'new@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': 'student',
            'password1': 'complexpass123',
            'password2': 'complexpass123'
        }, follow=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(User.objects.filter(username='newuser').exists())
    
    def test_login_view(self):
        """Test user login"""
        User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'testpass123'
        }, follow=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue('_auth_user_id' in self.client.session)


class StatusUpdateTest(TestCase):
    """Test status updates"""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            password='testpass123'
        )
        self.client = Client()
        self.client.login(username='testuser', password='testpass123')
    
    def test_create_status(self):
        """Test creating a status update"""
        response = self.client.post(reverse('accounts:status_create'), {
            'content': 'Test status update',
            'is_public': True
        }, follow=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            StatusUpdate.objects.filter(
                user=self.user,
                content='Test status update'
            ).exists()
        )